import { ref, computed } from 'vue'
import {
  createSession,
  listSessions,
  deleteSession,
  chatStream,
} from '@/api/agent'

export interface AgentMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  isStreaming?: boolean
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

  const currentSession = computed(() =>
    sessions.value.find((s) => s.id === currentSessionId.value),
  )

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
      sessions.value = [...sessions.value, session as AgentSession]
      currentSessionId.value = (session as AgentSession).id
      messages.value = []
    } catch (error) {
      throw new Error('Failed to create session')
    }
  }

  function switchSession(id: string): void {
    currentSessionId.value = id
    messages.value = []
  }

  async function removeSession(id: string): Promise<void> {
    try {
      await deleteSession(id)
      sessions.value = sessions.value.filter((s) => s.id !== id)
      if (currentSessionId.value === id) {
        currentSessionId.value =
          sessions.value.length > 0 ? sessions.value[0].id : ''
        messages.value = []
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

    try {
      await chatStream(
        currentSessionId.value,
        content.trim(),
        (chunk: string) => {
          try {
            const parsed = JSON.parse(chunk)
            const eventType = parsed.type
            const eventData = parsed.data ?? ''

            if (eventType === 'content' || eventType === 'response') {
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, content: msg.content + eventData }
                  : msg,
              )
            } else if (eventType === 'thinking') {
              // Thinking events are displayed via isStreaming flag
            } else if (eventType === 'tool_call') {
              // Tool call events can be shown as metadata later
            } else if (eventType === 'done') {
              messages.value = messages.value.map((msg) =>
                msg.id === assistantMessage.id
                  ? { ...msg, isStreaming: false }
                  : msg,
              )
              isStreaming.value = false
            }
          } catch {
            // If chunk is not valid JSON, treat as raw content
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
  }

  function clearMessages(): void {
    messages.value = []
  }

  return {
    messages,
    sessions,
    currentSessionId,
    currentSession,
    isStreaming,
    loadSessions,
    newSession,
    switchSession,
    removeSession,
    sendMessage,
    clearMessages,
  }
}