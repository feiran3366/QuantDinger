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
        v-if="message.role === 'assistant' && message.thinking?.length"
        :blocks="message.thinking"
      />
      <div
        v-if="message.role === 'assistant' && message.isStreaming && !message.content && !message.thinking?.length"
        class="thinking-placeholder"
      >
        <a-spin size="small" />
        <span class="thinking-placeholder-text">{{ t('agent.thinking') }}</span>
      </div>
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
import { useI18n } from 'vue-i18n'
import type { AgentMessage } from '@/composables/useAgentChat'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import AgentThinkingIndicator from './AgentThinkingIndicator.vue'

defineProps<{
  message: AgentMessage
}>()

const { t } = useI18n()
</script>

<style scoped>
.message-item {
  display: flex;
  gap: 12px;
  padding: 12px 0;
}

.message-item--user {
  flex-direction: row-reverse;
}

.message-item--assistant {
  flex-direction: row;
}

.message-avatar {
  flex-shrink: 0;
}

.message-item--user .message-body {
  display: flex;
  justify-content: flex-end;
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
  background: var(--color-hover);
  color: var(--color-muted-foreground);
}

.avatar--assistant {
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.message-body {
  flex: 1;
  min-width: 0;
}

.thinking-placeholder {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
}

.thinking-placeholder-text {
  color: var(--color-muted-foreground);
  font-size: 13px;
  animation: thinking-pulse 1.5s ease-in-out infinite;
}

@keyframes thinking-pulse {
  0%, 100% { opacity: 0.6; }
  50% { opacity: 1; }
}

.message-content {
  max-width: 85%;
}

.message-item--user .message-content {
  background: var(--color-active);
  padding: 10px 14px;
  border-radius: 12px 12px 4px 12px;
}

.message-item--assistant .message-content {
  padding: 2px 0;
}

.user-text {
  margin: 0;
  line-height: 1.6;
  font-size: 14px;
  color: var(--color-foreground);
}
</style>