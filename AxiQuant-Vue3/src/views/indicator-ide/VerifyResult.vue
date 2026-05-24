<template>
  <a-card :title="t('indicatorIde.verifyResult')" class="verify-result-card">
    <a-result
      :status="result.status === 'success' ? 'success' : 'error'"
      :title="result.status === 'success' ? t('indicatorIde.verifySuccess') : t('indicatorIde.verifyFail')"
    >
      <template #extra>
        <div v-if="result.status === 'error' && result.error" class="error-section">
          <a-alert :message="t('indicatorIde.errorDetail')" :description="result.error" type="error" show-icon />
        </div>
        <div v-if="result.status === 'success' && result.output" class="output-section">
          <a-collapse>
            <a-collapse-panel :header="t('indicatorIde.outputPreview')">
              <pre class="output-preview">{{ formatOutput(result.output) }}</pre>
            </a-collapse-panel>
          </a-collapse>
        </div>
        <div v-if="result.metrics" class="metrics-section">
          <a-descriptions :title="t('indicatorIde.metrics')" bordered :column="2" size="small">
            <a-descriptions-item v-for="(value, key) in result.metrics" :key="key" :label="String(key)">
              {{ formatMetricValue(value) }}
            </a-descriptions-item>
          </a-descriptions>
        </div>
      </template>
    </a-result>
  </a-card>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { VerifyResult } from '@/api/indicator'

const { t } = useI18n()

defineProps<{
  result: VerifyResult
}>()

function formatOutput(output: unknown[]): string {
  try {
    return JSON.stringify(output, null, 2)
  } catch {
    return String(output)
  }
}

function formatMetricValue(value: unknown): string {
  if (typeof value === 'number') {
    return String(value)
  }
  try {
    return JSON.stringify(value)
  } catch {
    return String(value)
  }
}
</script>

<style scoped>
.verify-result-card {
  margin-top: 16px;
}

.error-section {
  margin-top: 8px;
}

.output-section {
  margin-top: 8px;
}

.metrics-section {
  margin-top: 12px;
}

.output-preview {
  max-height: 300px;
  overflow: auto;
  font-family: Menlo, Monaco, 'Courier New', monospace;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-word;
  background: #f5f5f5;
  padding: 8px;
  border-radius: 4px;
}
</style>