<template>
  <div class="thinking-container">
    <template v-for="block in blocks" :key="block.iteration">
      <div
        v-if="block.isStreaming"
        class="thinking-block thinking-block--streaming"
      >
        <div class="thinking-header">
          <a-spin size="small" />
          <span class="thinking-label">{{ t('agent.thinking') }}</span>
        </div>
        <div
          v-if="block.content"
          :ref="(el) => setStreamingRef(block.iteration, el as HTMLElement | null)"
          class="thinking-content"
        >
          {{ block.content }}
        </div>
      </div>
      <div
        v-else
        class="thinking-block thinking-block--done"
        @click="toggle(block.iteration)"
      >
        <div class="thinking-header">
          <RightOutlined
            :class="['thinking-chevron', { 'thinking-chevron--expanded': expanded[block.iteration] }]"
          />
          <span class="thinking-label">{{ t('agent.thoughtProcess') }}</span>
        </div>
        <div v-show="expanded[block.iteration]" class="thinking-content">
          {{ block.content }}
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { reactive, watch, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { RightOutlined } from '@ant-design/icons-vue'
import type { ThinkingBlock } from '@/composables/useAgentChat'

const props = defineProps<{
  blocks: ThinkingBlock[]
}>()

const { t } = useI18n()
const expanded = reactive<Record<number, boolean>>({})
const streamingRefs = reactive<Record<number, HTMLElement | null>>({})

function toggle(iteration: number): void {
  expanded[iteration] = !expanded[iteration]
}

function setStreamingRef(iteration: number, el: HTMLElement | null): void {
  streamingRefs[iteration] = el
}

watch(
  () => props.blocks.filter((b) => b.isStreaming).map((b) => b.content),
  () => {
    nextTick(() => {
      for (const block of props.blocks) {
        if (block.isStreaming && streamingRefs[block.iteration]) {
          const el = streamingRefs[block.iteration]!
          el.scrollTop = el.scrollHeight
        }
      }
    })
  },
)
</script>

<style scoped>
.thinking-container {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}

.thinking-block {
  border-left: 2px solid var(--color-accent);
  border-radius: 4px;
  padding: 8px 12px;
  background: var(--color-muted);
}

.thinking-block--done {
  cursor: pointer;
}

.thinking-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.thinking-label {
  color: var(--color-muted-foreground);
  font-size: var(--font-size-xs);
  font-weight: 500;
}

.thinking-chevron {
  font-size: 10px;
  color: var(--color-muted-foreground);
  transition: transform 0.2s ease;
}

.thinking-chevron--expanded {
  transform: rotate(90deg);
}

.thinking-content {
  margin-top: 6px;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-xs);
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 300px;
  overflow-y: auto;
}

.thinking-block--streaming .thinking-label {
  animation: thinking-pulse 1.5s ease-in-out infinite;
}

@keyframes thinking-pulse {
  0%, 100% { opacity: 0.6; }
  50% { opacity: 1; }
}
</style>
