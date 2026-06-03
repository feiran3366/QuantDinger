import { ref, computed } from 'vue'
import {
  createSession,
  listSessions,
  deleteSession,
  updateSession,
  getSessionMessages,
  chatStream,
} from '@/api/agent'

export interface ThinkingBlock {
  iteration: number
  content: string
  isStreaming: boolean
}

export interface AgentMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  isStreaming?: boolean
  thinking?: ThinkingBlock[]
}

export interface AgentSession {
  id: string
  title: string
  created_at: string
  updated_at: string
}

export function useAgentChat() {
  const messages = ref<AgentMessage[]>([])
  const sessions = ref<AgentSession[]>([])
  const currentSessionId = ref<string>('')
  const isStreaming = ref<boolean>(false)
  const inputText = ref<string>('')

  // Cache messages per session so switching doesn't lose history
  const messagesCache = new Map<string, AgentMessage[]>()

  const currentSession = computed(() =>
    sessions.value.find((s) => s.id === currentSessionId.value),
  )

  function _cacheCurrentMessages(): void {
    if (currentSessionId.value) {
      messagesCache.set(currentSessionId.value, [...messages.value])
    }
  }

  /** Move the current session to the top of the list so the most recently
   *  active session always appears first — matches the backend's
   *  ORDER BY updated_at DESC ordering. */
  function _reorderCurrentSessionToTop(): void {
    const sid = currentSessionId.value
    if (!sid) return
    const idx = sessions.value.findIndex((s) => s.id === sid)
    if (idx <= 0) return // already at top or not found
    const session = sessions.value[idx]
    // Update updated_at locally to reflect the latest activity
    const updated = { ...session, updated_at: new Date().toISOString() }
    sessions.value = [updated, ...sessions.value.slice(0, idx), ...sessions.value.slice(idx + 1)]
  }

  async function loadSessions(): Promise<void> {
    try {
      const result = await listSessions()
      sessions.value = result as AgentSession[]
      if (result.length > 0 && !currentSessionId.value) {
        currentSessionId.value = result[0].id
      }
    } catch (error) {
      sessions.value = []
    }
  }

  async function newSession(title?: string): Promise<void> {
    try {
      const session = await createSession({ title })
      // Prepend new session so it appears at the top of the list
      sessions.value = [session as AgentSession, ...sessions.value]
      currentSessionId.value = (session as AgentSession).id
      messages.value = []
    } catch (error) {
      throw new Error('Failed to create session')
    }
  }

  async function switchSession(id: string): Promise<void> {
    if (id === currentSessionId.value) return

    // Save current session messages to cache before switching
    _cacheCurrentMessages()

    currentSessionId.value = id

    // Try cache first, then load from backend
    if (messagesCache.has(id)) {
      messages.value = [...messagesCache.get(id)!]
    } else {
      try {
        const backendMessages = await getSessionMessages(id)
        messages.value = backendMessages.map((m: any) => ({
          id: `msg_${m.timestamp}_${Math.random().toString(36).slice(2, 7)}`,
          role: m.role as 'user' | 'assistant',
          content: m.content ?? '',
          timestamp: m.timestamp ?? '',
          thinking: m.reasoning
            ? [{ iteration: 1, content: m.reasoning, isStreaming: false }]
            : undefined,
        }))
        messagesCache.set(id, [...messages.value])
      } catch {
        messages.value = []
      }
    }
  }

  async function removeSession(id: string): Promise<void> {
    try {
      await deleteSession(id)
      sessions.value = sessions.value.filter((s) => s.id !== id)
      messagesCache.delete(id)
      if (currentSessionId.value === id) {
        currentSessionId.value =
          sessions.value.length > 0 ? sessions.value[0].id : ''
        if (currentSessionId.value) {
          await switchSession(currentSessionId.value)
        } else {
          messages.value = []
        }
      }
    } catch (error) {
      throw new Error('Failed to delete session')
    }
  }

  function generateMessageId(): string {
    return `msg_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`
  }

  async function sendMessage(content: string): Promise<void> {
    if (!content.trim() || isStreaming.value) return

    // Ensure a session exists
    if (!currentSessionId.value) {
      await newSession()
    }

    const wasEmpty = messages.value.length === 0

    const userMessage: AgentMessage = {
      id: generateMessageId(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date().toISOString(),
    }

    const assistantMessage: AgentMessage = {
      id: generateMessageId(),
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
    }

    messages.value = [...messages.value, userMessage, assistantMessage]
    isStreaming.value = true

    // Update session title from first user message
    if (wasEmpty) {
      const title = content.trim().slice(0, 30)
      try {
        const updated = await updateSession(currentSessionId.value, { title })
        sessions.value = sessions.value.map((s) =>
          s.id === currentSessionId.value
            ? { ...s, title: (updated as AgentSession)?.title ?? title }
            : s,
        )
      } catch {
        // Fallback: update locally even if backend fails
        sessions.value = sessions.value.map((s) =>
          s.id === currentSessionId.value ? { ...s, title } : s,
        )
      }
    }

    try {
      await chatStream(
        currentSessionId.value,
        content.trim(),
        (chunk: string) => {
          try {
            const parsed = JSON.parse(chunk)
            const eventType = parsed.type
            const eventData = parsed.data ?? ''

            if (eventType === 'text_clear') {
              // New ReAct iteration started — clear previous intermediate text
              // so only the final answer remains visible
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, content: '' }
                  : msg,
              )
            } else if (eventType === 'text_delta') {
              const delta = typeof eventData === 'object' ? eventData.delta ?? '' : String(eventData)
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, content: msg.content + delta }
                  : msg,
              )
            } else if (eventType === 'content' || eventType === 'response') {
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, content: msg.content + eventData }
                  : msg,
              )
            } else if (eventType === 'thinking_start') {
              const iter = typeof eventData === 'object' ? eventData.iter ?? 1 : 1
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? {
                      ...msg,
                      thinking: [
                        ...(msg.thinking || []),
                        { iteration: iter, content: '', isStreaming: true },
                      ],
                    }
                  : msg,
              )
            } else if (eventType === 'thinking' || eventType === 'thinking_delta') {
              const delta = typeof eventData === 'object' ? eventData.delta ?? '' : String(eventData)
              const iter = typeof eventData === 'object' ? eventData.iter ?? 1 : 1
              messages.value = messages.value.map((msg) => {
                if (msg.id !== assistantMessage.id) return msg
                const thinking = [...(msg.thinking || [])]
                const blockIdx = thinking.findIndex((b) => b.iteration === iter)
                if (blockIdx >= 0) {
                  thinking[blockIdx] = {
                    ...thinking[blockIdx],
                    content: thinking[blockIdx].content + delta,
                  }
                } else {
                  thinking.push({ iteration: iter, content: delta, isStreaming: true })
                }
                return { ...msg, thinking }
              })
            } else if (eventType === 'thinking_done') {
              const reasoning =
                typeof eventData === 'object'
                  ? eventData.content ?? eventData.reasoning ?? ''
                  : String(eventData)
              const iter = typeof eventData === 'object' ? eventData.iter ?? 1 : 1
              if (reasoning) {
                messages.value = messages.value.map((msg) => {
                  if (msg.id !== assistantMessage.id) return msg
                  const thinking = [...(msg.thinking || [])]
                  const blockIdx = thinking.findIndex((b) => b.iteration === iter)
                  if (blockIdx >= 0) {
                    thinking[blockIdx] = {
                      ...thinking[blockIdx],
                      content: thinking[blockIdx].content || reasoning,
                      isStreaming: false,
                    }
                  } else {
                    thinking.push({ iteration: iter, content: reasoning, isStreaming: false })
                  }
                  return { ...msg, thinking }
                })
              }
            } else if (eventType === 'tool_call') {
              // Tool call events can be shown as metadata later
            } else if (eventType === 'tool_result') {
              const toolData = typeof eventData === 'object' ? eventData : { tool: 'unknown', status: 'ok' }
              if (toolData.summary) {
                messages.value = messages.value.map((msg) =>
                  msg.id === assistantMessage.id
                    ? { ...msg, content: msg.content + `\n**${toolData.tool}**: ${toolData.summary}\n\n` }
                    : msg,
                )
              }
            } else if (eventType === 'error') {
              const reason = typeof eventData === 'object' ? eventData.reason ?? '' : String(eventData)
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, content: msg.content + `\n**Error**: ${reason}`, isStreaming: false }
                  : msg,
              )
              isStreaming.value = false
            } else if (eventType === 'done') {
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, isStreaming: false }
                  : msg,
              )
              isStreaming.value = false
            }
          } catch {
            messages.value = messages.value.map((msg) =>
              msg.id === assistantMessage.id
                ? { ...msg, content: msg.content + chunk }
                : msg,
            )
          }
        },
        () => {
          messages.value = messages.value.map((msg) =>
            msg.id === assistantMessage.id
              ? { ...msg, isStreaming: false }
              : msg,
          )
          isStreaming.value = false
          // Move current session to top of list (latest activity first)
          _reorderCurrentSessionToTop()
          _cacheCurrentMessages()
        },
        (error: Error) => {
          messages.value = messages.value.map((msg) =>
            msg.id === assistantMessage.id
              ? {
                  ...msg,
                  content: `Error: ${error.message}`,
                  isStreaming: false,
                }
              : msg,
          )
          isStreaming.value = false
        },
      )
    } catch (error) {
      messages.value = messages.value.map((msg) =>
        msg.id === assistantMessage.id
          ? {
              ...msg,
              content: `Error: ${error instanceof Error ? error.message : 'Unknown error'}`,
              isStreaming: false,
            }
          : msg,
      )
      isStreaming.value = false
    }

    _cacheCurrentMessages()
  }

  function fillInput(text: string): void {
    inputText.value = text
  }

  return {
    messages,
    sessions,
    currentSessionId,
    currentSession,
    isStreaming,
    inputText,
    loadSessions,
    newSession,
    switchSession,
    removeSession,
    sendMessage,
    fillInput,
  }
}