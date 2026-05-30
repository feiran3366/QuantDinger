import { ref, computed } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import {
  getIndicators,
  saveIndicator as apiSave,
  deleteIndicator as apiDelete,
  pinIndicator as apiPin,
  aiGenerate,
  codeQualityHints as apiQualityHints,
  type Indicator,
  type CodeQualityHint,
} from '@/api/indicator'

export function useIndicatorEditor() {
  const { t } = useI18n()

  const indicators = ref<Indicator[]>([])
  const selectedIndicatorId = ref<number | null>(null)
  const currentCode = ref('')
  const currentName = ref('')
  const codeDirty = ref(false)
  const loading = ref(false)
  const saving = ref(false)
  const aiGenerating = ref(false)
  const codeQualityHints = ref<CodeQualityHint[]>([])
  const aiDebugSummary = ref<Record<string, unknown> | null>(null)
  const chartVisibleIndicatorIds = ref<number[]>([])

  const selectedIndicator = computed(() =>
    indicators.value.find(i => i.id === selectedIndicatorId.value) || null
  )

  const selectedIndicatorIsPurchased = computed(() =>
    selectedIndicator.value ? Number(selectedIndicator.value.is_buy) === 1 : false
  )

  async function loadIndicators() {
    loading.value = true
    try {
      indicators.value = await getIndicators()
    } catch { /* silent */ } finally {
      loading.value = false
    }
  }

  function selectIndicator(id: number) {
    const ind = indicators.value.find(i => i.id === id)
    if (!ind) return
    selectedIndicatorId.value = id
    currentCode.value = ind.code
    currentName.value = ind.name
    codeDirty.value = false
  }

  function handleNewIndicator() {
    selectedIndicatorId.value = null
    currentCode.value = ''
    currentName.value = ''
    codeDirty.value = false
  }

  function updateCode(code: string) {
    currentCode.value = code
    codeDirty.value = true
  }

  function updateName(name: string) {
    currentName.value = name
    codeDirty.value = true
  }

  async function saveIndicator() {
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
      if (selectedIndicatorId.value) {
        payload.id = selectedIndicatorId.value
      }
      const saved = await apiSave(payload)
      selectedIndicatorId.value = saved.id
      codeDirty.value = false
      message.success(t('indicatorIde.saved'))
      await loadIndicators()
    } catch {
      message.error(t('indicatorIde.saveFail'))
    } finally {
      saving.value = false
    }
  }

  async function saveAsNew(name: string) {
    if (!name.trim()) {
      message.warning(t('indicatorIde.saveAsNameRequired'))
      return
    }
    if (!currentCode.value.trim()) {
      message.warning(t('indicatorIde.saveAsNeedCode'))
      return
    }

    saving.value = true
    try {
      const saved = await apiSave({ name, code: currentCode.value })
      selectedIndicatorId.value = saved.id
      currentName.value = name
      codeDirty.value = false
      message.success(t('indicatorIde.saveAsSuccess'))
      await loadIndicators()
    } catch {
      message.error(t('indicatorIde.saveAsFailed'))
    } finally {
      saving.value = false
    }
  }

  async function deleteIndicator() {
    if (!selectedIndicatorId.value) return
    try {
      await apiDelete(selectedIndicatorId.value)
      message.success(t('indicatorIde.deleted'))
      selectedIndicatorId.value = null
      currentCode.value = ''
      currentName.value = ''
      codeDirty.value = false
      await loadIndicators()
    } catch {
      message.error(t('indicatorIde.deleteFail'))
    }
  }

  async function handleAiGenerate(prompt: string) {
    aiGenerating.value = true
    aiDebugSummary.value = null
    try {
      const result = await aiGenerate(prompt, currentCode.value || undefined)
      if (result.error) {
        message.error(result.error)
        return
      }
      currentCode.value = result.code
      currentName.value = result.name
      codeDirty.value = true

      const saved = await apiSave({ name: result.name, code: result.code })
      selectedIndicatorId.value = saved.id
      codeDirty.value = false
      message.success(t('indicatorIde.aiGenerated'))
      await loadIndicators()
    } catch {
      message.error(t('indicatorIde.aiGenerateFail'))
    } finally {
      aiGenerating.value = false
    }
  }

  async function runCodeQualityCheck() {
    if (!currentCode.value.trim()) return
    try {
      codeQualityHints.value = await apiQualityHints(currentCode.value)
    } catch { /* silent */ }
  }

  function isIndicatorChartVisible(id: number): boolean {
    return chartVisibleIndicatorIds.value.includes(id)
  }

  function toggleChartIndicator(id: number, visible: boolean) {
    if (visible) {
      chartVisibleIndicatorIds.value = [...chartVisibleIndicatorIds.value, id]
    } else {
      chartVisibleIndicatorIds.value = chartVisibleIndicatorIds.value.filter(i => i !== id)
    }
  }

  const activeIndicators = computed(() =>
    indicators.value
      .filter(i => chartVisibleIndicatorIds.value.includes(i.id))
      .map(i => ({ id: i.id, code: i.code, name: i.name }))
  )

  async function pinIndicator(id: number, pinned: boolean) {
    try {
      await apiPin(id, pinned ? 1 : 0)
      await loadIndicators()
    } catch {
      message.error(t('indicatorIde.pinFailed'))
    }
  }

  async function renameIndicator(id: number, newName: string) {
    if (!newName.trim()) {
      message.warning(t('indicatorIde.indicatorName'))
      return
    }
    const ind = indicators.value.find(i => i.id === id)
    if (!ind) return
    try {
      await apiSave({ id, name: newName, code: ind.code })
      if (selectedIndicatorId.value === id) {
        currentName.value = newName
      }
      await loadIndicators()
      message.success(t('indicatorIde.renamed'))
    } catch {
      message.error(t('indicatorIde.renameFailed'))
    }
  }

  async function copyIndicator(id: number) {
    const ind = indicators.value.find(i => i.id === id)
    if (!ind) return
    const copyName = `${ind.name} (copy)`
    try {
      const saved = await apiSave({ name: copyName, code: ind.code })
      selectedIndicatorId.value = saved.id
      currentCode.value = ind.code
      currentName.value = copyName
      codeDirty.value = false
      await loadIndicators()
      message.success(t('indicatorIde.copySuccess'))
    } catch {
      message.error(t('indicatorIde.copyFailed'))
    }
  }

  return {
    indicators,
    selectedIndicatorId,
    selectedIndicator,
    selectedIndicatorIsPurchased,
    currentCode,
    currentName,
    codeDirty,
    loading,
    saving,
    aiGenerating,
    codeQualityHints,
    aiDebugSummary,
    chartVisibleIndicatorIds,
    activeIndicators,
    loadIndicators,
    selectIndicator,
    handleNewIndicator,
    updateCode,
    updateName,
    saveIndicator,
    saveAsNew,
    deleteIndicator,
    handleAiGenerate,
    runCodeQualityCheck,
    isIndicatorChartVisible,
    toggleChartIndicator,
    pinIndicator,
    renameIndicator,
    copyIndicator,
  }
}
