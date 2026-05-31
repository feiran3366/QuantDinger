<template>
  <div class="indicator-ide">
    <div class="ide-main">
      <!-- Code rail (collapsed state) -->
      <div
        v-show="!codeDrawerVisible"
        class="ide-code-rail"
        role="button"
        tabindex="0"
        @click="codeDrawerVisible = true"
        @keyup.enter="codeDrawerVisible = true"
      >
        <CodeOutlined class="ide-code-rail__icon" />
        <span class="ide-code-rail__label">{{ t('indicatorIde.codeRailLabel') }}</span>
      </div>

      <!-- Left panel with tabs -->
      <div v-show="codeDrawerVisible" class="ide-left" :class="{ 'ide-panel--fullscreen': editorFullscreen }">
        <div class="ide-left-tabs">
          <a-segmented
            v-model:value="leftTab"
            :options="[
              { value: 'code', label: t('indicatorIde.tabCode') },
              { value: 'indicators', label: t('indicatorIde.tabIndicators') },
              { value: 'watchlist', label: t('indicatorIde.tabWatchlist') },
            ]"
            size="small"
            block
          />
        </div>

        <div class="ide-left-content">
          <CodePanel
            v-show="leftTab === 'code'"
            :code="editor.currentCode.value"
            :indicator-name="editor.currentName.value"
            :is-purchased="editor.selectedIndicatorIsPurchased.value"
            :code-dirty="editor.codeDirty.value"
            :selected-indicator-id="editor.selectedIndicatorId.value"
            :ai-generating="editor.aiGenerating.value"
            :code-quality-hints="editor.codeQualityHints.value"
            :ai-debug-summary="editor.aiDebugSummary.value"
            @update:code="editor.updateCode"
            @update:indicator-name="editor.updateName"
            @save="editor.saveIndicator"
            @delete="handleDelete"
            @create="editor.handleNewIndicator"
            @publish="publishModalOpen = true"
            @save-as="saveAsModalOpen = true"
            @create-strategy="handleCreateStrategy"
            @ai-generate="editor.handleAiGenerate"
            @quality-check="editor.runCodeQualityCheck"
            @toggle-fullscreen="editorFullscreen = !editorFullscreen"
            @run-on-chart="toggleChartIndicatorRun"
          />

          <IndicatorListPanel
            v-show="leftTab === 'indicators'"
            :indicators="editor.indicators.value"
            @edit="handleIndicatorEdit"
            @rename="editor.renameIndicator"
            @copy="editor.copyIndicator"
            @delete="handleDeleteById"
            @pin="editor.pinIndicator"
            @create="handleIndicatorCreate"
          />

          <WatchlistPanel
            v-show="leftTab === 'watchlist'"
            :items="wl.watchlist.value"
            :selected-key="wl.selectedWatchlistKey.value"
            @select="handleWatchlistSelect"
            @remove="handleWatchlistRemove"
            @pin="handleWatchlistPin"
            @add="addSymbolModalOpen = true"
          />
        </div>

        <div class="ide-code-drawer-handle" @click.stop="codeDrawerVisible = false">
          <DoubleLeftOutlined />
          <span>{{ t('indicatorIde.hideCode') }}</span>
        </div>
      </div>

      <!-- Right panel: Workspace tabs -->
      <div class="ide-right" :class="{ 'ide-panel--fullscreen': chartFullscreen }">
        <a-tabs v-model:activeKey="workspaceTab" type="card" size="small" class="ide-workspace-tabs">
          <!-- Chart Tab -->
          <a-tab-pane key="chart" :tab="t('indicatorIde.workspaceTabChart')">
            <div class="ide-workspace-pane ide-workspace-pane--chart">
              <div class="chart-panel">
                <div class="chart-panel-toolbar">
                  <div class="chart-panel-toolbar-top">
                    <span class="chart-panel-toolbar-title">{{ t('indicatorIde.chartWindow') }}</span>
                    <div class="chart-panel-toolbar-actions">
                      <a-tooltip :title="codeDrawerVisible ? t('indicatorIde.hideCode') : t('indicatorIde.showCode')">
                        <a-button size="small" @click="codeDrawerVisible = !codeDrawerVisible">
                          <template #icon><CodeOutlined /></template>
                        </a-button>
                      </a-tooltip>
                      <a-tooltip :title="chartFullscreen ? t('indicatorIde.exitFullscreen') : t('indicatorIde.fullscreenChart')">
                        <a-button size="small" @click="chartFullscreen = !chartFullscreen">
                          <template #icon><FullscreenOutlined v-if="!chartFullscreen" /><FullscreenExitOutlined v-else /></template>
                        </a-button>
                      </a-tooltip>
                    </div>
                  </div>
                  <div class="chart-panel-toolbar-controls">
                    <div class="ide-toolbar-group">
                      <span class="ide-toolbar-label">{{ t('indicatorIde.toolbar.watchlist') }}</span>
                      <a-select
                        :value="wl.selectedWatchlistKey.value"
                        class="ide-toolbar-select"
                        size="small"
                        show-search
                        allow-clear
                        option-label-prop="label"
                        :placeholder="t('indicatorIde.toolbar.watchlist')"
                        @change="handleWatchlistChange"
                      >
                        <a-select-option
                          v-for="w in wl.watchlist.value"
                          :key="`${w.market}:${w.symbol}`"
                          :value="`${w.market}:${w.symbol}`"
                          :label="`${w.symbol} ${w.name || ''}`"
                        >
                          <span class="wl-opt-tag" :class="wl.isCnEtf(w.symbol) ? 'wl-mkt-ETF' : 'wl-mkt-' + w.market">{{ wl.marketLabel(w.market, w.symbol) }}</span>
                          <strong>{{ w.symbol }}</strong>
                          <span v-if="w.name" class="wl-opt-name">{{ w.name }}</span>
                        </a-select-option>
                        <a-select-option key="__add__" value="__add__" label="">
                          <PlusOutlined /> {{ t('indicatorIde.addSymbol') }}
                        </a-select-option>
                      </a-select>
                    </div>
                    <div class="ide-toolbar-group">
                      <span class="ide-toolbar-label">{{ t('indicatorIde.toolbar.timeframe') }}</span>
                      <a-radio-group v-model:value="wl.timeframe.value" button-style="solid" size="small">
                        <a-radio-button value="5m">5m</a-radio-button>
                        <a-radio-button value="15m">15m</a-radio-button>
                        <a-radio-button value="30m">30m</a-radio-button>
                        <a-radio-button value="1H">1H</a-radio-button>
                        <a-radio-button value="4H">4H</a-radio-button>
                        <a-radio-button value="1D">1D</a-radio-button>
                        <a-radio-button value="1W">1W</a-radio-button>
                      </a-radio-group>
                    </div>
                    <div class="ide-toolbar-group">
                      <span class="ide-toolbar-label">{{ t('indicatorIde.toolbar.indicator') }}</span>
                      <a-dropdown :trigger="['click']">
                        <a-button size="small">
                          {{ indicatorToolbarSummary }}
                          <DownOutlined />
                        </a-button>
                        <template #overlay>
                          <div class="ide-indicator-overlay">
                            <div class="ide-indicator-overlay-hint">{{ t('indicatorIde.chartPickHint') }}</div>
                            <div v-if="!editor.indicators.value.length" class="ide-indicator-overlay-empty">
                              {{ t('indicatorIde.noIndicatorsYet') }}
                            </div>
                            <div v-else class="ide-indicator-overlay-list">
                              <div
                                v-for="ind in editor.indicators.value"
                                :key="ind.id"
                                class="ide-indicator-row"
                              >
                                <a-checkbox
                                  :checked="editor.isIndicatorChartVisible(ind.id)"
                                  @change="(e: any) => editor.toggleChartIndicator(ind.id, e.target.checked)"
                                />
                                <span
                                  class="ide-indicator-name"
                                  :class="{ active: editor.selectedIndicatorId.value === ind.id }"
                                  @click="editor.selectIndicator(ind.id)"
                                >{{ ind.name || ('Indicator #' + ind.id) }}</span>
                                <a-tag v-if="Number(ind.is_buy) === 1" color="purple" class="ide-indicator-purchased-tag">
                                  {{ t('indicatorIde.purchasedBadge') }}
                                </a-tag>
                              </div>
                            </div>
                          </div>
                        </template>
                      </a-dropdown>
                    </div>
                  </div>
                </div>
                <KlineChart
                  :symbol="wl.symbol.value"
                  :market="wl.market.value"
                  :timeframe="wl.timeframe.value"
                  :active-indicators="editor.activeIndicators.value"
                  :user-id="0"
                />
              </div>
            </div>
          </a-tab-pane>

          <!-- Backtest Tab -->
          <a-tab-pane key="backtest" :tab="t('indicatorIde.workspaceTabBacktest')">
            <div class="ide-workspace-pane ide-workspace-pane--backtest">
              <BacktestParams
                v-model:start-date="bt.startDate.value"
                v-model:end-date="bt.endDate.value"
                v-model:initial-capital="bt.initialCapital.value"
                v-model:leverage="bt.leverage.value"
                v-model:commission="bt.commission.value"
                v-model:slippage="bt.slippage.value"
                v-model:trade-direction="bt.tradeDirection.value"
                v-model:enable-mtf="bt.enableMtf.value"
                :running="bt.running.value"
                :can-run="canRunBacktest"
                :selected-indicator-id="editor.selectedIndicatorId.value"
                @run="handleRunBacktest"
                @show-history="historyDrawerOpen = true"
              />
              <BacktestResults
                :result="bt.result.value"
                :running="bt.running.value"
                :elapsed-sec="bt.elapsedSec.value"
              />
              <div v-if="bt.hasResult.value && !bt.running.value" class="ai-optimize-card">
                <div class="ai-optimize-card-inner">
                  <ExperimentOutlined class="ai-optimize-icon" />
                  <div class="ai-optimize-body">
                    <div class="ai-optimize-title">{{ t('indicatorIde.aiOptimize') }}</div>
                    <div class="ai-optimize-desc">{{ t('indicatorIde.aiOptimizeHint') }}</div>
                  </div>
                  <a-button type="primary" size="small" @click="workspaceTab = 'experiment'">
                    <template #icon><ThunderboltOutlined /></template>
                    {{ t('indicatorIde.aiOptimize') }}
                  </a-button>
                </div>
              </div>
            </div>
          </a-tab-pane>

          <!-- Experiment Tab -->
          <a-tab-pane key="experiment" :tab="t('indicatorIde.aiExperimentTab')">
            <div class="ide-workspace-pane ide-workspace-pane--experiment">
              <ExperimentPanel
                :running="exp.experimentRunning.value"
                :run-kind="exp.experimentRunKind.value"
                :tune-mode="exp.tuneMode.value"
                :structured-tune-method="exp.structuredTuneMethod.value"
                :current-round="exp.experimentCurrentRound.value"
                :max-rounds="exp.experimentMaxRounds.value"
                :progress-pct="exp.experimentProgressPct.value"
                :live-hint="exp.experimentLiveHint.value"
                :round-scores="exp.experimentRoundScores.value"
                :result="exp.experimentResult.value"
                :has-result="exp.hasExperimentResult.value"
                @update:tune-mode="exp.tuneMode.value = $event"
                @update:structured-tune-method="exp.structuredTuneMethod.value = $event"
                @run-ai="handleRunAiExperiment"
                @run-structured="handleRunStructuredTune"
                @apply-candidate="handleApplyCandidate"
              />
            </div>
          </a-tab-pane>
        </a-tabs>
      </div>
    </div>

    <!-- Modals -->
    <PublishModal
      :open="publishModalOpen"
      :indicator-name="editor.currentName.value"
      @close="publishModalOpen = false"
      @confirm="handlePublish"
    />
    <SaveAsModal
      :open="saveAsModalOpen"
      :default-name="editor.currentName.value"
      @close="saveAsModalOpen = false"
      @confirm="handleSaveAs"
    />
    <AddSymbolModal
      :open="addSymbolModalOpen"
      @close="addSymbolModalOpen = false"
      @add="handleAddSymbol"
    />
    <BacktestHistoryDrawer
      :open="historyDrawerOpen"
      :indicator-id="editor.selectedIndicatorId.value"
      @close="historyDrawerOpen = false"
      @select="handleHistorySelect"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { message, Modal } from 'ant-design-vue'
import {
  CodeOutlined,
  DoubleLeftOutlined,
  FullscreenOutlined,
  FullscreenExitOutlined,
  PlusOutlined,
  DownOutlined,
  ThunderboltOutlined,
  ExperimentOutlined,
} from '@ant-design/icons-vue'
import { saveIndicator } from '@/api/indicator'
import CodePanel from './components/CodePanel.vue'
import IndicatorListPanel from './components/IndicatorListPanel.vue'
import WatchlistPanel from './components/WatchlistPanel.vue'
import KlineChart from './components/KlineChart.vue'
import BacktestParams from './components/BacktestParams.vue'
import BacktestResults from './components/BacktestResults.vue'
import ExperimentPanel from './components/ExperimentPanel.vue'
import PublishModal from './components/PublishModal.vue'
import SaveAsModal from './components/SaveAsModal.vue'
import AddSymbolModal from './components/AddSymbolModal.vue'
import BacktestHistoryDrawer from './components/BacktestHistoryDrawer.vue'
import { useIndicatorEditor } from './composables/useIndicatorEditor'
import { useBacktest } from './composables/useBacktest'
import { useExperiment } from './composables/useExperiment'
import { useWatchlist } from './composables/useWatchlist'

const { t } = useI18n()

const editor = useIndicatorEditor()
const bt = useBacktest()
const exp = useExperiment()
const wl = useWatchlist()

const codeDrawerVisible = ref(true)
const editorFullscreen = ref(false)
const chartFullscreen = ref(false)
const workspaceTab = ref('chart')
const leftTab = ref<'code' | 'indicators' | 'watchlist'>('code')
const publishModalOpen = ref(false)
const saveAsModalOpen = ref(false)
const addSymbolModalOpen = ref(false)
const historyDrawerOpen = ref(false)

const canRunBacktest = computed(() =>
  !!editor.selectedIndicatorId.value && !!wl.symbol.value
)

const indicatorToolbarSummary = computed(() => {
  const count = editor.chartVisibleIndicatorIds.value.length
  if (count === 0) return t('indicatorIde.indicatorPickPlaceholder')
  return t('indicatorIde.indicatorCountOnChart', { n: count })
})

function handleWatchlistChange(val: string) {
  if (val === '__add__') {
    addSymbolModalOpen.value = true
    return
  }
  wl.selectWatchlistItem(val)
}

function handleRunBacktest() {
  bt.run(
    editor.currentCode.value,
    wl.symbol.value,
    wl.market.value,
    wl.timeframe.value,
  )
}

function handleDelete() {
  if (!editor.selectedIndicatorId.value) return
  Modal.confirm({
    title: t('common.warning'),
    content: t('common.confirm'),
    onOk: () => editor.deleteIndicator(),
  })
}

function handlePublish(data: { pricingType: string; price: number; vipFree: boolean; description: string }) {
  if (!editor.selectedIndicatorId.value) return
  saveIndicator({
    id: editor.selectedIndicatorId.value,
    publish_to_community: 1,
    pricing_type: data.pricingType,
    price: data.price,
    vip_free: data.vipFree ? 1 : 0,
    description: data.description,
  } as any).then(() => {
    message.success(t('indicatorIde.publishSuccess'))
    publishModalOpen.value = false
    editor.loadIndicators()
  }).catch(() => {
    message.error(t('indicatorIde.publishFailed'))
  })
}

function handleSaveAs(name: string) {
  editor.saveAsNew(name)
  saveAsModalOpen.value = false
}

function handleAddSymbol(item: { symbol: string; market: string; name: string }) {
  wl.addToWatchlist(item)
  addSymbolModalOpen.value = false
}

function handleHistorySelect(_runId: string) {
  historyDrawerOpen.value = false
}

function handleCreateStrategy() {
  // Navigate to strategy creation with current indicator
}

function toggleChartIndicatorRun() {
  if (!editor.selectedIndicatorId.value) return
  const id = editor.selectedIndicatorId.value
  const visible = !editor.isIndicatorChartVisible(id)
  editor.toggleChartIndicator(id, visible)
}

function handleIndicatorEdit(id: number) {
  editor.selectIndicator(id)
  leftTab.value = 'code'
}

function handleIndicatorCreate() {
  editor.handleNewIndicator()
  leftTab.value = 'code'
}

function handleDeleteById(id: number) {
  const prev = editor.selectedIndicatorId.value
  editor.selectedIndicatorId.value = id
  editor.deleteIndicator().then(() => {
    if (prev !== id) editor.selectedIndicatorId.value = prev
  })
}

function handleWatchlistSelect(item: { market: string; symbol: string }) {
  wl.selectWatchlistItem(`${item.market}:${item.symbol}`)
}

function handleWatchlistRemove(item: { market: string; symbol: string }) {
  wl.removeFromWatchlist(item.market, item.symbol)
}

function handleWatchlistPin(item: { market: string; symbol: string }, pinned: boolean) {
  wl.pinWatchlistItem(item.market, item.symbol, pinned)
}

function handleRunAiExperiment() {
  exp.runAiExperiment({
    code: editor.currentCode.value,
    symbol: wl.symbol.value,
    market: wl.market.value,
    timeframe: wl.timeframe.value,
    startDate: bt.startDate.value,
    endDate: bt.endDate.value,
    initialCapital: bt.initialCapital.value,
    leverage: bt.leverage.value,
    commission: bt.commission.value,
    slippage: bt.slippage.value,
    tradeDirection: bt.tradeDirection.value,
  })
}

function handleRunStructuredTune() {
  exp.runStructuredTune({
    code: editor.currentCode.value,
    symbol: wl.symbol.value,
    market: wl.market.value,
    timeframe: wl.timeframe.value,
    startDate: bt.startDate.value,
    endDate: bt.endDate.value,
    initialCapital: bt.initialCapital.value,
    leverage: bt.leverage.value,
    commission: bt.commission.value,
    slippage: bt.slippage.value,
    tradeDirection: bt.tradeDirection.value,
    method: exp.structuredTuneMethod.value,
  })
}

function handleApplyCandidate(candidate: any) {
  const newCode = exp.applyCandidate(candidate, editor.currentCode.value)
  editor.updateCode(newCode)
}

onMounted(() => {
  editor.loadIndicators()
  wl.loadWatchlist()
  restoreUiState()
})

function restoreUiState() {
  const saved = localStorage.getItem('ide_ui_state')
  if (!saved) return
  try {
    const state = JSON.parse(saved)
    if (state.selectedIndicatorId) {
      editor.selectIndicator(state.selectedIndicatorId)
    }
    if (state.timeframe) wl.timeframe.value = state.timeframe
    if (state.chartVisibleIds) editor.chartVisibleIndicatorIds.value = state.chartVisibleIds
    if (state.leftTab) leftTab.value = state.leftTab
  } catch { /* ignore */ }
}

watch(leftTab, (val) => {
  const saved = localStorage.getItem('ide_ui_state')
  const state = saved ? JSON.parse(saved) : {}
  state.leftTab = val
  localStorage.setItem('ide_ui_state', JSON.stringify(state))
})
</script>

<style scoped>
.indicator-ide {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--color-background);
}

.ide-main {
  flex: 1;
  display: flex;
  overflow: hidden;
  gap: 0;
  height: 100%;
}

/* Code rail (collapsed state) */
.ide-code-rail {
  width: 36px;
  min-width: 36px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 16px;
  gap: 8px;
  background: var(--color-card);
  border-right: 1px solid var(--color-border);
  cursor: pointer;
  transition: background 0.2s;
}

.ide-code-rail:hover {
  background: var(--color-hover);
}

.ide-code-rail__icon {
  font-size: 18px;
  color: var(--color-muted-foreground);
}

.ide-code-rail__label {
  writing-mode: vertical-rl;
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  letter-spacing: 1px;
}

/* Left panel */
.ide-left {
  width: 420px;
  min-width: 320px;
  max-width: 50vw;
  display: flex;
  flex-direction: column;
  background: var(--color-card);
  border-right: 1px solid var(--color-border);
  position: relative;
  transition: width 0.2s;
}

.ide-left.ide-panel--fullscreen {
  position: fixed;
  inset: 0;
  width: 100% !important;
  max-width: 100vw;
  z-index: 1000;
}

.ide-left-tabs {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.ide-left-content {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.ide-right.ide-panel--fullscreen {
  position: fixed;
  inset: 0;
  width: 100% !important;
  max-width: 100vw;
  z-index: 1000;
  background: var(--color-background);
}

.ide-code-drawer-handle {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%) translateX(50%);
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 6px 4px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--color-muted-foreground);
  z-index: 10;
  transition: background 0.2s;
}

.ide-code-drawer-handle:hover {
  background: var(--color-hover);
  color: var(--color-foreground);
}

/* Right panel */
.ide-right {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Workspace tabs */
.ide-workspace-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.ide-workspace-tabs :deep(.ant-tabs-content-holder) {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.ide-workspace-tabs :deep(.ant-tabs-content) {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.ide-workspace-tabs :deep(.ant-tabs-tabpane) {
  height: 100%;
  overflow-y: auto;
}

.ide-workspace-tabs :deep(.ant-tabs-tabpane-active:has(.ide-workspace-pane--chart)) {
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.ide-workspace-pane {
  padding: 16px;
}

.ide-workspace-pane--chart {
  padding: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.ide-workspace-pane--backtest {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ide-workspace-pane--experiment {
  display: flex;
  flex-direction: column;
}

/* Chart panel */
.chart-panel {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chart-panel-toolbar {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
  background: var(--color-card);
}

.chart-panel-toolbar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.chart-panel-toolbar-title {
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-foreground);
}

.chart-panel-toolbar-actions {
  display: flex;
  gap: 4px;
}

.chart-panel-toolbar-controls {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.ide-toolbar-group {
  display: flex;
  align-items: center;
  gap: 6px;
}

.ide-toolbar-label {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  white-space: nowrap;
}

.ide-toolbar-select {
  min-width: 160px;
}

/* Watchlist option styling */
.wl-opt-tag {
  display: inline-block;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 3px;
  margin-right: 4px;
  font-weight: 600;
}

.wl-mkt-a_stock { background: var(--color-primary); color: #000; }
.wl-mkt-hk_stock { background: #ef4444; color: #fff; }
.wl-mkt-us_stock { background: #3b82f6; color: #fff; }
.wl-mkt-ETF { background: #10b981; color: #fff; }

.wl-opt-name {
  margin-left: 6px;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-xs);
}

/* Indicator overlay dropdown */
.ide-indicator-overlay {
  padding: 12px;
  min-width: 240px;
  background: var(--color-card);
  border-radius: 8px;
}

.ide-indicator-overlay-hint {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  margin-bottom: 8px;
}

.ide-indicator-overlay-empty {
  font-size: var(--font-size-sm);
  color: var(--color-muted-foreground);
  text-align: center;
  padding: 16px 0;
}

.ide-indicator-overlay-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.ide-indicator-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
}

.ide-indicator-name {
  cursor: pointer;
  font-size: var(--font-size-sm);
  color: var(--color-foreground);
  transition: color 0.2s;
}

.ide-indicator-name:hover,
.ide-indicator-name.active {
  color: var(--color-primary);
}

.ide-indicator-purchased-tag {
  font-size: 10px;
}

/* AI optimize card */
.ai-optimize-card {
  margin-top: 8px;
}

.ai-optimize-card-inner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--color-muted);
  border: 1px solid var(--color-border);
  border-radius: 8px;
}

.ai-optimize-icon {
  font-size: 24px;
  color: var(--color-accent);
}

.ai-optimize-body {
  flex: 1;
}

.ai-optimize-title {
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-foreground);
}

.ai-optimize-desc {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
}
</style>
