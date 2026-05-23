import request from './request'

interface Session {
  id: string
  title: string
  created_at: string
  updated_at: string
}

interface Message {
  role: string
  content: string
  timestamp: string
}

interface ModelInfo {
  id: string
  name: string
  provider: string
}

interface CreateSessionParams {
  title?: string
  model?: string
}

export function createSession(params?: CreateSessionParams): Promise<Session> {
  return request.post('/agent/sessions', params) as Promise<Session>
}

export function listSessions(): Promise<Session[]> {
  return request.get('/agent/sessions') as Promise<Session[]>
}

export function deleteSession(sessionId: string): Promise<void> {
  return request.delete(`/agent/sessions/${sessionId}`) as Promise<void>
}

export function listModels(): Promise<ModelInfo[]> {
  return request.get('/agent/models') as Promise<ModelInfo[]>
}

export async function chatStream(
  sessionId: string,
  message: string,
  onChunk: (chunk: string) => void,
  onDone: () => void,
  onError: (error: Error) => void,
): Promise<void> {
  const token = localStorage.getItem('token') || ''
  const response = await fetch(`/api/agent/sessions/${sessionId}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message }),
  })

  if (!response.ok) {
    onError(new Error(`HTTP ${response.status}: ${response.statusText}`))
    return
  }

  const reader = response.body?.getReader()
  if (!reader) {
    onError(new Error('No response body'))
    return
  }

  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) {
      onDone()
      break
    }

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6)
        if (data === '[DONE]') {
          onDone()
          return
        }
        onChunk(data)
      }
    }
  }
}