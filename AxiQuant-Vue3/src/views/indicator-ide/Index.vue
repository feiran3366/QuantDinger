<template>
  <div class="indicator-ide-page">
    <div class="ide-sidebar">
      <div class="sidebar-header">
        <h3>{{ t('indicatorIde.indicatorList') }}</h3>
        <a-button type="primary" size="small" @click="handleNewIndicator">
          {{ t('indicatorIde.newIndicator') }}
        </a-button>
      </div>
      <a-spin :spinning="loading">
        <a-empty v-if="indicators.length === 0" :description="t('indicatorIde.noIndicators')" />
        <div v-else class="indicator-list">
          <div
            v-for="item in indicators"
            :key="item.id"
            :class="['indicator-item', { active: currentIndicator?.id === item.id }]"
            @click="handleSelectIndicator(item)"
          >
            <div class="item-name">{{ item.name }}</div>
            <div class="item-time">{{ item.updatetime }}</div>
          </div>
        </div>
      </a-spin>
    </div>

    <div class="ide-main">
      <a-empty v-if="!currentIndicator && !isNewMode" :description="t('indicatorIde.selectIndicator')" />
      <template v-else>
        <CodeEditor
          :code="currentCode"
          :indicator-name="currentName"
          :saving="saving"
          :verifying="verifying"
          :has-existing-indicator="!!currentIndicator?.id"
          @update:code="currentCode = $event"
          @update:indicator-name="currentName = $event"
          @save="handleSave"
          @verify="handleVerify"
          @ai-generate="aiModalOpen = true"
          @delete="handleDelete"
        />

        <VerifyResult
          v-if="verifyResult"
          :result="verifyResult"
        />
      </template>
    </div>

    <AiGenerator
      :open="aiModalOpen"
      @generated="handleAiGenerated"
      @close="aiModalOpen = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { message, Modal } from 'ant-design-vue'
import {
  getIndicators,
  saveIndicator,
  deleteIndicator,
  verifyCode,
} from '@/api/indicator'
import type { Indicator, VerifyResult } from '@/api/indicator'
import CodeEditor from './CodeEditor.vue'
import AiGenerator from './AiGenerator.vue'
import VerifyResult from './VerifyResult.vue'

const { t } = useI18n()

const indicators = ref<Indicator[]>([])
const currentIndicator = ref<Indicator | null>(null)
const currentCode = ref<string>('')
const currentName = ref<string>('')
const isNewMode = ref<boolean>(false)
const loading = ref<boolean>(false)
const saving = ref<boolean>(false)
const verifying = ref<boolean>(false)
const verifyResult = ref<VerifyResult | null>(null)
const aiModalOpen = ref<boolean>(false)

async function fetchIndicators(): Promise<void> {
  loading.value = true
  try {
    const res = await getIndicators()
    indicators.value = res.data
  } catch {
    message.error(t('common.fail'))
  } finally {
    loading.value = false
  }
}

function handleSelectIndicator(item: Indicator): void {
  currentIndicator.value = item
  currentCode.value = item.code
  currentName.value = item.name
  isNewMode.value = false
  verifyResult.value = null
}

function handleNewIndicator(): void {
  currentIndicator.value = null
  currentCode.value = ''
  currentName.value = ''
  isNewMode.value = true
  verifyResult.value = null
}

async function handleSave(): Promise<void> {
  if (!currentName.value.trim()) {
    message.warning(t('indicatorIde.indicatorName'))
    return
  }
  if (!currentCode.value.trim()) {
    message.warning(t('indicatorIde.indicatorCode'))
    return
  }

  saving.value = true
  try {
    const payload: Partial<Indicator> = {
      name: currentName.value,
      code: currentCode.value,
    }
    if (currentIndicator.value?.id) {
      payload.id = currentIndicator.value.id
    }

    const res = await saveIndicator(payload)
    const saved = res.data

    currentIndicator.value = saved
    isNewMode.value = false
    message.success(t('indicatorIde.saved'))
    await fetchIndicators()
  } catch {
    message.error(t('indicatorIde.saveFail'))
  } finally {
    saving.value = false
  }
}

async function handleVerify(): Promise<void> {
  if (!currentCode.value.trim()) {
    message.warning(t('indicatorIde.indicatorCode'))
    return
  }

  verifying.value = true
  try {
    const res = await verifyCode(currentCode.value, currentName.value)
    verifyResult.value = res.data
  } catch {
    message.error(t('indicatorIde.verifyFail'))
  } finally {
    verifying.value = false
  }
}

async function handleDelete(): Promise<void> {
  if (!currentIndicator.value?.id) {
    return
  }

  Modal.confirm({
    title: t('common.warning'),
    content: t('common.confirm'),
    onOk: async () => {
      try {
        await deleteIndicator(currentIndicator.value!.id)
        message.success(t('indicatorIde.deleted'))
        currentIndicator.value = null
        currentCode.value = ''
        currentName.value = ''
        isNewMode.value = false
        verifyResult.value = null
        await fetchIndicators()
      } catch {
        message.error(t('indicatorIde.deleteFail'))
      }
    },
  })
}

function handleAiGenerated(code: string, name: string, description: string): void {
  currentCode.value = code
  currentName.value = name
  isNewMode.value = true
  currentIndicator.value = null
  message.success(t('indicatorIde.aiGenerated'))
}

onMounted(fetchIndicators)
</script>

<style scoped>
.indicator-ide-page {
  display: flex;
  height: 100%;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}

.ide-sidebar {
  width: 280px;
  flex-shrink: 0;
  border-right: 1px solid #f0f0f0;
  display: flex;
  flex-direction: column;
  padding: 16px;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.sidebar-header h3 {
  margin: 0;
  font-size: 16px;
}

.indicator-list {
  flex: 1;
  overflow-y: auto;
}

.indicator-item {
  padding: 8px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: background 0.2s;
}

.indicator-item:hover {
  background: #f5f5f5;
}

.indicator-item.active {
  background: #e6f7ff;
  border: 1px solid #91d5ff;
}

.item-name {
  font-size: 14px;
  font-weight: 500;
}

.item-time {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}

.ide-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 16px;
  min-width: 0;
  overflow-y: auto;
}
</style>