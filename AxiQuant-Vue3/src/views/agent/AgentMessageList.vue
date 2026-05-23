<template>
  <div ref="scrollContainer" class="message-list">
    <AgentQuickActions
      v-if="messages.length === 0"
      @send="handleQuickSend"
    />
    <template v-else>
      <AgentMessageItem
        v-for="message in messages"
        :key="message.id"
        :message="message"
      />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import type { AgentMessage } from '@/composables/useAgentChat'
import AgentMessageItem from './AgentMessageItem.vue'
import AgentQuickActions from './AgentQuickActions.vue'

const props = defineProps<{
  messages: AgentMessage[]
  isStreaming: boolean
}>()

const emit = defineEmits<{
  quickSend: [prompt: string]
}>()

const scrollContainer = ref<HTMLElement | null>(null)

function handleQuickSend(prompt: string): void {
  emit('quickSend', prompt)
}

function scrollToBottom(): void {
  nextTick(() => {
    if (scrollContainer.value) {
      scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
    }
  })
}

// Auto-scroll on new messages or streaming content updates
watch(
  () => props.messages.length,
  () => scrollToBottom(),
)

watch(
  () => props.messages[props.messages.length - 1]?.content,
  () => {
    if (props.isStreaming) {
      scrollToBottom()
    }
  },
)
</script>

<style scoped>
.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 20px;
  scroll-behavior: smooth;
}

.message-list::-webkit-scrollbar {
  width: 6px;
}

.message-list::-webkit-scrollbar-track {
  background: transparent;
}

.message-list::-webkit-scrollbar-thumb {
  background: #d9d9d9;
  border-radius: 3px;
}

.message-list::-webkit-scrollbar-thumb:hover {
  background: #bfbfbf;
}
</style>