<template>
  <a-modal
    :open="open"
    :title="t('indicatorIde.aiGenerate')"
    :confirm-loading="generating"
    @ok="handleGenerate"
    @cancel="handleClose"
  >
    <a-textarea
      v-model:value="prompt"
      :placeholder="t('indicatorIde.aiPrompt')"
      :rows="6"
    />
    <a-alert
      v-if="errorMessage"
      :message="errorMessage"
      type="error"
      show-icon
      style="margin-top: 12px"
    />
  </a-modal>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { aiGenerate } from '@/api/indicator'

const { t } = useI18n()

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  generated: [code: string, name: string, description: string]
  close: []
}>()

const prompt = ref<string>('')
const generating = ref<boolean>(false)
const errorMessage = ref<string>('')

async function handleGenerate(): Promise<void> {
  if (!prompt.value.trim()) {
    errorMessage.value = t('indicatorIde.aiPrompt')
    return
  }

  generating.value = true
  errorMessage.value = ''

  try {
    const res = await aiGenerate(prompt.value)
    const result = res.data

    if (result.error) {
      errorMessage.value = result.error
      return
    }

    emit('generated', result.code, result.name, result.description)
    prompt.value = ''
    handleClose()
  } catch {
    errorMessage.value = t('indicatorIde.aiGenerateFail')
  } finally {
    generating.value = false
  }
}

function handleClose(): void {
  errorMessage.value = ''
  emit('close')
}
</script>