<template>
  <div class="input-bar">
    <a-textarea
      ref="textareaRef"
      v-model:value="inputText"
      :placeholder="t('agent.inputPlaceholder')"
      :auto-size="{ minRows: 1, maxRows: 6 }"
      :disabled="isStreaming"
      class="input-textarea"
      @keydown="handleKeydown"
    />
    <a-button
      type="primary"
      :disabled="!inputText.trim() || isStreaming"
      class="send-button"
      @click="handleSend"
    >
      <template #icon><SendOutlined /></template>
      {{ t('agent.send') }}
    </a-button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { SendOutlined } from '@ant-design/icons-vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps<{
  isStreaming: boolean
}>()

const emit = defineEmits<{
  send: [content: string]
}>()

const inputText = ref<string>('')
const textareaRef = ref<HTMLElement | null>(null)

function handleKeydown(e: KeyboardEvent): void {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}

function handleSend(): void {
  const content = inputText.value.trim()
  if (!content || props.isStreaming) return
  emit('send', content)
  inputText.value = ''
}
</script>

<style scoped>
.input-bar {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  padding: 12px 20px;
  background: #fff;
  border-top: 1px solid #f0f0f0;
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