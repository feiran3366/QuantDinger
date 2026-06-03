<template>
  <div class="agent-chat-page">
    <AgentSessionList
      :sessions="sessions"
      :current-session-id="currentSessionId"
      class="chat-sidebar"
      @new="handleNewSession"
      @switch="handleSwitchSession"
      @remove="handleRemoveSession"
    />
    <div class="chat-main">
      <AgentMessageList
        :messages="messages"
        :is-streaming="isStreaming"
        @fill-input="handleFillInput"
      />
      <AgentInputBar
        v-model:text="inputText"
        :is-streaming="isStreaming"
        @send="handleSend"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useAgentChat } from '@/composables/useAgentChat'
import AgentSessionList from './AgentSessionList.vue'
import AgentMessageList from './AgentMessageList.vue'
import AgentInputBar from './AgentInputBar.vue'

const {
  messages,
  sessions,
  currentSessionId,
  isStreaming,
  inputText,
  loadSessions,
  newSession,
  switchSession,
  removeSession,
  sendMessage,
  fillInput,
} = useAgentChat()

onMounted(() => {
  loadSessions()
})

function handleNewSession(): void {
  newSession()
}

async function handleSwitchSession(id: string): Promise<void> {
  await switchSession(id)
}

function handleRemoveSession(id: string): void {
  removeSession(id)
}

function handleSend(content: string): void {
  sendMessage(content)
}

function handleFillInput(prompt: string): void {
  fillInput(prompt)
}
</script>

<style scoped>
.agent-chat-page {
  display: flex;
  height: 100%;
  flex: 1;
  overflow: hidden;
  background: var(--color-card);
  border-radius: 8px;
}

.chat-sidebar {
  width: 280px;
  flex-shrink: 0;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
</style>