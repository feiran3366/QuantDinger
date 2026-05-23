<template>
  <div :class="['message-item', `message-item--${message.role}`]">
    <div class="message-avatar">
      <div
        :class="[
          'avatar',
          message.role === 'user' ? 'avatar--user' : 'avatar--assistant',
        ]"
      >
        {{ message.role === 'user' ? 'U' : 'AI' }}
      </div>
    </div>
    <div class="message-body">
      <AgentThinkingIndicator
        v-if="message.role === 'assistant' && message.isStreaming && !message.content"
      />
      <div v-if="message.content" class="message-content">
        <MarkdownRenderer
          v-if="message.role === 'assistant'"
          :content="message.content"
        />
        <p v-else class="user-text">{{ message.content }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AgentMessage } from '@/composables/useAgentChat'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import AgentThinkingIndicator from './AgentThinkingIndicator.vue'

defineProps<{
  message: AgentMessage
}>()
</script>

<style scoped>
.message-item {
  display: flex;
  gap: 12px;
  padding: 12px 0;
}

.message-item--user {
  flex-direction: row;
}

.message-item--assistant {
  flex-direction: row;
}

.message-avatar {
  flex-shrink: 0;
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.avatar--user {
  background: #f0f0f0;
  color: #595959;
}

.avatar--assistant {
  background: #1890ff;
  color: #fff;
}

.message-body {
  flex: 1;
  min-width: 0;
}

.message-content {
  max-width: 85%;
}

.message-item--user .message-content {
  background: #e6f7ff;
  padding: 10px 14px;
  border-radius: 12px 12px 12px 4px;
}

.message-item--assistant .message-content {
  padding: 2px 0;
}

.user-text {
  margin: 0;
  line-height: 1.6;
  font-size: 14px;
}
</style>