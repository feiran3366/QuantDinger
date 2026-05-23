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
        @quick-send="handleSend"
      />
      <AgentInputBar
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
  loadSessions,
  newSession,
  switchSession,
  removeSession,
  sendMessage,
} = useAgentChat()

onMounted(() => {
  loadSessions()
})

function handleNewSession(): void {
  newSession()
}

function handleSwitchSession(id: string): void {
  switchSession(id)
}

function handleRemoveSession(id: string): void {
  removeSession(id)
}

function handleSend(content: string): void {
  sendMessage(content)
}
</script>

<style scoped>
.agent-chat-page {
  display: flex;
  height: 100%;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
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