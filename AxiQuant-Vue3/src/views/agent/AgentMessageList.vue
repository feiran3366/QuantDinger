<template>
  <div ref="scrollContainer" class="message-list">
    <AgentQuickActions
      v-if="messages.length === 0"
      @fill="handleFillInput"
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
  fillInput: [prompt: string]
}>()

const scrollContainer = ref<HTMLElement | null>(null)

function handleFillInput(prompt: string): void {
  emit('fillInput', prompt)
}

function scrollToBottom(): void {
  nextTick(() => {
    if (scrollContainer.value) {
      scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
    }
  })
}

watch(
  () => props.messages.length,
  () => scrollToBottom(),
)

watch(
  () => {
    const last = props.messages[props.messages.length - 1]
    return (last?.content ?? '') + (last?.thinking?.map((b) => b.content).join('') ?? '')
  },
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
  background: var(--color-scrollbar);
  border-radius: 3px;
}

.message-list::-webkit-scrollbar-thumb:hover {
  background: var(--color-scrollbar-hover);
}
</style>