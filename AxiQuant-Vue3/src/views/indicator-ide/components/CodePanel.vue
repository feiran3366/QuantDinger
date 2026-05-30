<template>
  <div class="code-panel">
    <!-- Toolbar -->
    <div class="code-toolbar">
      <div class="toolbar-left">
        <a-tooltip :title="t('indicatorIde.newIndicator')">
          <a-button size="small" @click="emit('create')">
            <template #icon><PlusOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('common.save')">
          <a-button size="small" :type="codeDirty ? 'primary' : 'default'" @click="emit('save')">
            <template #icon><SaveOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('common.delete')">
          <a-button size="small" danger :disabled="!selectedIndicatorId" @click="emit('delete')">
            <template #icon><DeleteOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('indicatorIde.publish')">
          <a-button size="small" :disabled="!selectedIndicatorId" @click="emit('publish')">
            <template #icon><CloudUploadOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('indicatorIde.createStrategy')">
          <a-button size="small" :disabled="!selectedIndicatorId" @click="emit('createStrategy')">
            <template #icon><RocketOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('indicatorIde.saveAs')">
          <a-button size="small" :disabled="!code" @click="emit('saveAs')">
            <template #icon><CopyOutlined /></template>
          </a-button>
        </a-tooltip>
      </div>
      <div class="toolbar-right">
        <a-tooltip :title="t('indicatorIde.runOnChart')">
          <a-button size="small" :disabled="!code" @click="emit('runOnChart')">
            <template #icon><LineChartOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-tooltip :title="t('indicatorIde.fullscreen')">
          <a-button size="small" @click="emit('toggleFullscreen')">
            <template #icon><FullscreenOutlined /></template>
          </a-button>
        </a-tooltip>
      </div>
    </div>

    <!-- Indicator Name Input -->
    <div class="indicator-name-bar">
      <a-input
        v-model:value="localName"
        :placeholder="t('indicatorIde.indicatorName')"
        allow-clear
        size="small"
        class="indicator-name-input"
        :disabled="isPurchased"
        @change="handleNameChange"
      />
    </div>

    <!-- Purchased Indicator Alert -->
    <a-alert
      v-if="isPurchased"
      type="info"
      :message="t('indicatorIde.purchasedReadonly')"
      show-icon
      class="purchased-alert"
    />

    <!-- Code Editor -->
    <div class="code-editor-wrapper" ref="editorContainerRef"></div>

    <!-- Code Quality Panel -->
    <div class="quality-panel">
      <div class="panel-header" @click="qualityExpanded = !qualityExpanded">
        <span class="panel-title">{{ t('indicatorIde.codeQuality') }}</span>
        <span class="hint-count" v-if="codeQualityHints.length">
          {{ codeQualityHints.length }}
        </span>
        <DownOutlined :class="['expand-icon', { expanded: qualityExpanded }]" />
      </div>
      <div v-show="qualityExpanded" class="panel-body">
        <div v-if="!codeQualityHints.length" class="empty-hints">
          {{ t('indicatorIde.noQualityHints') }}
        </div>
        <div v-else class="hint-list">
          <div
            v-for="(hint, idx) in sortedHints"
            :key="idx"
            :class="['hint-item', `hint-${hint.severity}`]"
          >
            <a-tag :color="severityColor(hint.severity)" size="small">
              {{ hint.severity }}
            </a-tag>
            <span class="hint-code">{{ hint.code }}</span>
            <span class="hint-message">{{ hint.message }}</span>
          </div>
        </div>
        <a-button
          size="small"
          class="quality-check-btn"
          :loading="aiGenerating"
          @click="emit('qualityCheck')"
        >
          {{ t('indicatorIde.qualityCheck') }}
        </a-button>
      </div>
    </div>

    <!-- AI Debug Card -->
    <div v-if="aiDebugSummary" class="ai-debug-card">
      <div class="debug-header">{{ t('indicatorIde.aiDebugResult') }}</div>
      <div class="debug-body">
        <div v-if="(aiDebugSummary as any).fixed?.length" class="debug-section">
          <span class="debug-label debug-fixed">{{ t('indicatorIde.fixed') }}</span>
          <ul>
            <li v-for="(msg, i) in (aiDebugSummary as any).fixed" :key="'f' + i">{{ msg }}</li>
          </ul>
        </div>
        <div v-if="(aiDebugSummary as any).remaining?.length" class="debug-section">
          <span class="debug-label debug-remaining">{{ t('indicatorIde.remaining') }}</span>
          <ul>
            <li v-for="(msg, i) in (aiDebugSummary as any).remaining" :key="'r' + i">{{ msg }}</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- AI Generation Panel -->
    <div class="ai-panel">
      <div class="panel-header" @click="aiExpanded = !aiExpanded">
        <span class="panel-title">{{ t('indicatorIde.aiGenerate') }}</span>
        <a-spin v-if="aiGenerating" size="small" />
        <DownOutlined :class="['expand-icon', { expanded: aiExpanded }]" />
      </div>
      <div v-show="aiExpanded" class="panel-body ai-panel-body">
        <a-textarea
          v-model:value="aiPrompt"
          :placeholder="t('indicatorIde.aiPrompt')"
          :rows="3"
          :disabled="aiGenerating"
          class="ai-textarea"
        />
        <a-button
          type="primary"
          size="small"
          :loading="aiGenerating"
          :disabled="!aiPrompt.trim()"
          class="ai-generate-btn"
          @click="handleAiGenerate"
        >
          {{ t('indicatorIde.aiGenerate') }}
        </a-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  PlusOutlined,
  SaveOutlined,
  DeleteOutlined,
  CloudUploadOutlined,
  RocketOutlined,
  CopyOutlined,
  LineChartOutlined,
  FullscreenOutlined,
  DownOutlined,
} from '@ant-design/icons-vue'
import { EditorView, basicSetup } from 'codemirror'
import { python } from '@codemirror/lang-python'
import { EditorState } from '@codemirror/state'

interface QualityHint {
  code: string
  severity: string
  message: string
}

const props = defineProps<{
  code: string
  indicatorName: string
  isPurchased: boolean
  codeDirty: boolean
  selectedIndicatorId: number | null
  aiGenerating: boolean
  codeQualityHints: QualityHint[]
  aiDebugSummary: object | null
}>()

const emit = defineEmits<{
  'update:code': [code: string]
  'update:indicatorName': [name: string]
  save: []
  delete: []
  create: []
  publish: []
  saveAs: []
  createStrategy: []
  aiGenerate: [prompt: string]
  qualityCheck: []
  toggleFullscreen: []
  runOnChart: []
}>()

const { t } = useI18n()

const editorContainerRef = ref<HTMLElement | null>(null)
const qualityExpanded = ref(false)
const aiExpanded = ref(true)
const aiPrompt = ref('')
const localName = ref(props.indicatorName)

let editorView: EditorView | null = null
let isInternalUpdate = false

watch(() => props.indicatorName, (val) => {
  localName.value = val
})

function handleNameChange() {
  emit('update:indicatorName', localName.value)
}

const darkTheme = EditorView.theme({
  '&': {
    backgroundColor: 'var(--color-muted)',
    color: 'var(--color-foreground)',
    fontSize: 'var(--font-size-sm)',
    borderRadius: '8px',
  },
  '.cm-content': {
    caretColor: 'var(--color-primary)',
    fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
  },
  '.cm-cursor': {
    borderLeftColor: 'var(--color-primary)',
  },
  '&.cm-focused .cm-selectionBackground, .cm-selectionBackground': {
    backgroundColor: 'var(--color-selection-bg) !important',
  },
  '.cm-gutters': {
    backgroundColor: 'var(--color-card)',
    color: 'var(--color-muted-foreground)',
    border: 'none',
  },
  '.cm-activeLine': {
    backgroundColor: 'var(--color-hover)',
  },
  '.cm-activeLineGutter': {
    backgroundColor: 'var(--color-hover)',
  },
}, { dark: true })

const severityOrder: Record<string, number> = { error: 0, warning: 1, info: 2 }

const sortedHints = computed(() =>
  [...props.codeQualityHints].sort(
    (a, b) => (severityOrder[a.severity] ?? 3) - (severityOrder[b.severity] ?? 3)
  )
)

function severityColor(severity: string): string {
  switch (severity) {
    case 'error': return 'red'
    case 'warning': return 'orange'
    default: return 'default'
  }
}

function handleAiGenerate(): void {
  if (aiPrompt.value.trim()) {
    emit('aiGenerate', aiPrompt.value.trim())
  }
}

function initEditor(): void {
  if (!editorContainerRef.value) return

  const updateListener = EditorView.updateListener.of((update) => {
    if (update.docChanged && !isInternalUpdate) {
      const newCode = update.state.doc.toString()
      emit('update:code', newCode)
    }
  })

  const readOnly = props.isPurchased
    ? EditorState.readOnly.of(true)
    : EditorState.readOnly.of(false)

  const state = EditorState.create({
    doc: props.code,
    extensions: [basicSetup, python(), darkTheme, updateListener, readOnly],
  })

  editorView = new EditorView({
    state,
    parent: editorContainerRef.value,
  })
}

watch(() => props.code, (newCode) => {
  if (!editorView) return
  const currentCode = editorView.state.doc.toString()
  if (newCode !== currentCode) {
    isInternalUpdate = true
    editorView.dispatch({
      changes: {
        from: 0,
        to: editorView.state.doc.length,
        insert: newCode,
      },
    })
    isInternalUpdate = false
  }
})

watch(() => props.isPurchased, () => {
  if (editorView) {
    editorView.destroy()
    editorView = null
    nextTick(initEditor)
  }
})

onMounted(initEditor)

onBeforeUnmount(() => {
  if (editorView) {
    editorView.destroy()
    editorView = null
  }
})
</script>

<style scoped>
.code-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--color-card);
  overflow-y: auto;
}

.code-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.indicator-name-bar {
  padding: 6px 12px;
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.indicator-name-input {
  width: 100%;
}

.dev-guide-bar {
  padding: 6px 12px;
  font-size: var(--font-size-xs);
  border-bottom: 1px solid var(--color-border-light);
  flex-shrink: 0;
}

.dev-guide-bar a {
  color: var(--color-primary);
  text-decoration: none;
}

.dev-guide-bar a:hover {
  text-decoration: underline;
}

.purchased-alert {
  margin: 8px 12px 0;
  flex-shrink: 0;
}

.code-editor-wrapper {
  flex: 1;
  min-height: 200px;
  margin: 8px 12px;
  border-radius: 8px;
  overflow: hidden;
  background: var(--color-muted);
}

.code-editor-wrapper :deep(.cm-editor) {
  height: 100%;
}

.code-editor-wrapper :deep(.cm-scroller) {
  overflow: auto;
}

.quality-panel,
.ai-panel {
  border-top: 1px solid var(--color-border);
  flex-shrink: 0;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  transition: background var(--transition-duration) var(--transition-easing);
}

.panel-header:hover {
  background: var(--color-hover);
}

.panel-title {
  font-size: var(--font-size-sm);
  font-weight: 500;
  color: var(--color-foreground);
}

.hint-count {
  font-size: var(--font-size-xs);
  color: var(--color-warning);
  font-weight: 600;
}

.expand-icon {
  margin-left: auto;
  font-size: 10px;
  color: var(--color-muted-foreground);
  transition: transform var(--transition-duration) var(--transition-easing);
}

.expand-icon.expanded {
  transform: rotate(180deg);
}

.panel-body {
  padding: 8px 12px 12px;
}

.empty-hints {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  padding: 4px 0;
}

.hint-list {
  max-height: 150px;
  overflow-y: auto;
  margin-bottom: 8px;
}

.hint-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 4px 0;
  font-size: var(--font-size-xs);
  line-height: 1.4;
}

.hint-item.hint-error .hint-message {
  color: var(--color-destructive);
}

.hint-item.hint-warning .hint-message {
  color: var(--color-warning);
}

.hint-item.hint-info .hint-message {
  color: var(--color-muted-foreground);
}

.hint-code {
  color: var(--color-muted-foreground);
  font-family: monospace;
  white-space: nowrap;
}

.hint-message {
  color: var(--color-foreground);
}

.quality-check-btn {
  margin-top: 4px;
}

.ai-debug-card {
  border-top: 1px solid var(--color-border);
  padding: 8px 12px 12px;
  flex-shrink: 0;
}

.debug-header {
  font-size: var(--font-size-sm);
  font-weight: 500;
  color: var(--color-foreground);
  margin-bottom: 8px;
}

.debug-body {
  font-size: var(--font-size-xs);
}

.debug-section {
  margin-bottom: 6px;
}

.debug-label {
  font-weight: 600;
  display: inline-block;
  margin-bottom: 2px;
}

.debug-fixed {
  color: var(--color-success);
}

.debug-remaining {
  color: var(--color-warning);
}

.debug-section ul {
  margin: 0;
  padding-left: 16px;
  color: var(--color-muted-foreground);
}

.debug-section li {
  margin-bottom: 2px;
}

.ai-panel-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ai-textarea {
  background: var(--color-muted);
  border-color: var(--color-border);
  color: var(--color-foreground);
  resize: none;
}

.ai-generate-btn {
  align-self: flex-end;
}
</style>
