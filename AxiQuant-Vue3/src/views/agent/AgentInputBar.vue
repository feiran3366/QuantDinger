<template>
  <div class="input-bar">
    <a-textarea
      ref="textareaRef"
      :value="text"
      :placeholder="t('agent.inputPlaceholder')"
      :auto-size="{ minRows: 1, maxRows: 6 }"
      :disabled="isStreaming"
      class="input-textarea"
      @update:value="(v: string) => emit('update:text', v)"
      @keydown="handleKeydown"
    />
    <a-button
      type="primary"
      :disabled="!props.text.trim() || isStreaming"
      class="send-button"
      @click="handleSend"
    >
      <template #icon><SendOutlined /></template>
      {{ t('agent.send') }}
    </a-button>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { SendOutlined } from '@ant-design/icons-vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps<{
  isStreaming: boolean
  text: string
}>()

const emit = defineEmits<{
  'update:text': [value: string]
  send: [content: string]
}>()

const textareaRef = ref<InstanceType<typeof HTMLTextAreaElement> | null>(null)

// When external text changes (e.g. from quick action fill), focus the input
watch(
  () => props.text,
  (newVal, oldVal) => {
    if (newVal && !oldVal) {
      nextTick(() => {
        textareaRef.value?.focus()
      })
    }
  },
)

function handleKeydown(e: KeyboardEvent): void {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}

function handleSend(): void {
  const content = props.text.trim()
  if (!content || props.isStreaming) return
  emit('send', content)
  emit('update:text', '')
}
</script>

<style scoped>
.input-bar {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  padding: 12px 20px;
  background: var(--color-card);
  border-top: 1px solid var(--color-border);
}

.input-textarea {
  flex: 1;
  border-radius: 8px;
  resize: none;
}

.send-button {
  height: 40px;
  border-radius: 8px;
  flex-shrink: 0;
}
</style>