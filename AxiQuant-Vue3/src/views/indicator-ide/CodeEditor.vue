<template>
  <div class="code-editor">
    <div class="editor-toolbar">
      <a-input
        :value="indicatorName"
        :placeholder="t('indicatorIde.indicatorName')"
        style="width: 240px"
        @update:value="emit('update:indicatorName', $event)"
      />
      <div class="toolbar-actions">
        <a-button type="primary" :loading="saving" @click="emit('save')">
          {{ t('indicatorIde.save') }}
        </a-button>
        <a-button :loading="verifying" @click="emit('verify')">
          {{ t('indicatorIde.verify') }}
        </a-button>
        <a-button @click="emit('aiGenerate')">
          {{ t('indicatorIde.aiGenerate') }}
        </a-button>
        <a-button
          v-if="hasExistingIndicator"
          danger
          @click="emit('delete')"
        >
          {{ t('indicatorIde.delete') }}
        </a-button>
      </div>
    </div>
    <a-textarea
      :value="code"
      :placeholder="t('indicatorIde.indicatorCode')"
      :rows="20"
      class="code-area"
      @update:value="emit('update:code', $event)"
    />
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

defineProps<{
  code: string
  indicatorName: string
  saving: boolean
  verifying: boolean
  hasExistingIndicator: boolean
}>()

const emit = defineEmits<{
  'update:code': [value: string]
  'update:indicatorName': [value: string]
  save: []
  verify: []
  aiGenerate: []
  delete: []
}>()
</script>

<style scoped>
.code-editor {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.editor-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.code-area {
  font-family: Menlo, Monaco, 'Courier New', monospace;
  flex: 1;
  min-height: 400px;
  resize: vertical;
}
</style>