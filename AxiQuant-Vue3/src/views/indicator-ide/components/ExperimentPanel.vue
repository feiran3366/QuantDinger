<template>
  <div class="experiment-panel">
    <!-- Launch state -->
    <template v-if="!running && !hasResult">
      <div class="panel-header">
        <h3 class="panel-title">{{ t('experiment.smartTuning') }}</h3>
        <p class="panel-desc">{{ t('experiment.smartTuningDesc') }}</p>
      </div>

      <div class="mode-selector">
        <a-select
          :value="tuneMode"
          @change="(val: string) => emit('update:tuneMode', val as 'ai' | 'structured')"
          style="width: 100%"
        >
          <a-select-option value="structured">{{ t('experiment.structuredSweep') }}</a-select-option>
          <a-select-option value="ai">{{ t('experiment.aiTuning') }}</a-select-option>
        </a-select>
      </div>

      <!-- Structured mode -->
      <div v-if="tuneMode === 'structured'" class="structured-section">
        <div class="method-pills">
          <button
            v-for="method in methods"
            :key="method.value"
            class="method-pill"
            :class="{ active: structuredTuneMethod === method.value }"
            @click="emit('update:structuredTuneMethod', method.value)"
          >
            {{ method.label }}
          </button>
        </div>
        <a-button type="primary" block :loading="running" @click="emit('runStructured')">
          <template #icon><ThunderboltOutlined /></template>
          {{ t('experiment.runSweep') }}
        </a-button>
      </div>

      <!-- AI mode -->
      <div v-if="tuneMode === 'ai'" class="ai-section">
        <div class="feature-list">
          <div class="feature-item">
            <RobotOutlined class="feature-icon" />
            <span>{{ t('experiment.featureAutoAnalyze') }}</span>
          </div>
          <div class="feature-item">
            <FundOutlined class="feature-icon" />
            <span>{{ t('experiment.featureRegime') }}</span>
          </div>
          <div class="feature-item">
            <SafetyOutlined class="feature-icon" />
            <span>{{ t('experiment.featureOverfit') }}</span>
          </div>
        </div>
        <a-button type="primary" block :loading="running" @click="emit('runAi')">
          <template #icon><ExperimentOutlined /></template>
          {{ t('experiment.runAi') }}
        </a-button>
      </div>
    </template>

    <!-- Running state -->
    <template v-else-if="running">
      <div class="running-header">
        <a-spin size="small" />
        <span class="running-label">
          {{ runKind === 'llm' ? t('experiment.aiTuning') : t('experiment.structuredSweep') }}
        </span>
        <span class="running-elapsed">{{ formatElapsed }}</span>
      </div>

      <a-progress
        :percent="progressPct"
        :stroke-color="'var(--color-primary)'"
        :trail-color="'var(--color-muted)'"
        :show-info="true"
        :format="() => `${currentRound}/${maxRounds}`"
      />

      <p v-if="liveHint && runKind === 'llm'" class="live-hint">{{ liveHint }}</p>

      <div v-if="roundScores.length" class="round-scores">
        <span
          v-for="(score, idx) in roundScores"
          :key="idx"
          class="round-badge"
        >
          R{{ idx + 1 }}: {{ score.toFixed(1) }}
        </span>
      </div>
    </template>

    <!-- Results state -->
    <template v-else-if="hasResult && result">
      <!-- No valid candidates (all rounds failed) -->
      <template v-if="!strategies.length">
        <div class="no-results-card">
          <p class="no-results-msg">{{ t('experiment.noValidCandidates') }}</p>
          <div v-if="result.rounds?.length" class="round-errors">
            <div v-for="(rd, idx) in result.rounds" :key="idx" class="round-error-item">
              <span class="round-label">R{{ rd.round }}</span>
              <span class="round-error-text">{{ rd.error || t('experiment.unknownError') }}</span>
            </div>
          </div>
          <div v-if="regimeLabel" class="regime-info">
            <span class="regime-label">{{ t('experiment.regime') }}:</span>
            <span class="regime-value">{{ regimeLabel }}</span>
          </div>
        </div>
      </template>

      <!-- Valid results -->
      <template v-else>
        <div class="results-section">
          <!-- Best candidate -->
          <div class="best-candidate-card">
            <div class="best-header">
              <span class="best-label">{{ t('experiment.bestCandidate') }}</span>
              <span class="score-badge">{{ bestScore.toFixed(1) }}</span>
            </div>
            <div class="best-metrics">
              <div class="metric-item">
                <span class="metric-label">{{ t('experiment.totalReturn') }}</span>
                <span class="metric-value" :class="metricColor(bestResult.totalReturn)">
                  {{ formatPct(bestResult.totalReturn) }}
                </span>
              </div>
              <div class="metric-item">
                <span class="metric-label">{{ t('experiment.maxDrawdown') }}</span>
                <span class="metric-value loss">
                  {{ formatPct(bestResult.maxDrawdown) }}
                </span>
              </div>
              <div class="metric-item">
                <span class="metric-label">{{ t('experiment.sharpe') }}</span>
                <span class="metric-value" :class="metricColor(bestResult.sharpeRatio)">
                  {{ formatNum(bestResult.sharpeRatio, 2) }}
                </span>
              </div>
              <div class="metric-item">
                <span class="metric-label">{{ t('experiment.trades') }}</span>
                <span class="metric-value neutral">{{ bestResult.totalTrades ?? 0 }}</span>
              </div>
            </div>
            <div v-if="regimeLabel" class="regime-badge">
              {{ t('experiment.regime') }}: {{ regimeLabel }}
            </div>
            <div class="best-actions">
              <a-button type="primary" @click="emit('applyCandidate', strategies[0])">
                {{ t('experiment.apply') }}
              </a-button>
              <a-button @click="emit('applyCandidate', strategies[0])">
                {{ t('experiment.applyAndBacktest') }}
              </a-button>
            </div>
          </div>

          <!-- Candidate ranking -->
          <div class="candidate-list">
            <div
              v-for="(candidate, idx) in strategies"
              :key="candidate.name"
              class="candidate-card"
              @click="emit('applyCandidate', candidate)"
            >
              <div class="candidate-rank">#{{ candidate.rank ?? idx + 1 }}</div>
              <div class="candidate-info">
                <div class="candidate-name">{{ candidate.name }}</div>
                <div class="candidate-metrics-row">
                  <span :class="metricColor(candidate.result?.totalReturn)">
                    {{ formatPct(candidate.result?.totalReturn) }}
                  </span>
                  <span class="metric-sep">|</span>
                  <span>Sharpe {{ formatNum(candidate.result?.sharpeRatio, 2) }}</span>
                </div>
                <div class="candidate-overrides">
                  <a-tag v-for="(val, key) in flatOverrides(candidate.overrides)" :key="key" size="small">
                    {{ key }}={{ val }}
                  </a-tag>
                </div>
              </div>
              <div class="candidate-score">{{ getOverallScore(candidate).toFixed(1) }}</div>
            </div>
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  ThunderboltOutlined,
  ExperimentOutlined,
  RobotOutlined,
  FundOutlined,
  SafetyOutlined,
} from '@ant-design/icons-vue'

const { t } = useI18n()

interface CandidateResult {
  totalReturn?: number | null
  maxDrawdown?: number | null
  sharpeRatio?: number | null
  totalTrades?: number | null
}

interface StrategyScore {
  overallScore: number
  grade?: string
}

interface Candidate {
  name: string
  rank?: number
  source?: string
  reasoning?: string
  score: number | StrategyScore
  overrides: Record<string, unknown>
  result?: CandidateResult
  oosResult?: CandidateResult
}

interface RegimeInfo {
  regime?: string
  label?: string
  confidence?: number
  strategyFamilies?: string[]
}

interface TuneResult {
  regime?: RegimeInfo | null
  generatorHints?: Record<string, unknown> | null
  indicatorParams?: Array<{ name: string; type: string; default: number | string; description: string }>
  rounds?: Array<Record<string, unknown>>
  rankedStrategies?: Candidate[]
  bestStrategyOutput?: Record<string, unknown> | null
  oosValidation?: Record<string, unknown> | null
  scoringWeights?: Record<string, number> | null
  experiment?: Record<string, unknown>
}

const props = defineProps<{
  running: boolean
  runKind: 'llm' | 'structured'
  tuneMode: 'ai' | 'structured'
  structuredTuneMethod: 'grid' | 'random' | 'de' | 'tpe'
  currentRound: number
  maxRounds: number
  progressPct: number
  liveHint: string
  roundScores: number[]
  result: TuneResult | null
  hasResult: boolean
}>()

const emit = defineEmits<{
  'update:tuneMode': [value: 'ai' | 'structured']
  'update:structuredTuneMethod': [value: 'grid' | 'random' | 'de' | 'tpe']
  runAi: []
  runStructured: []
  applyCandidate: [candidate: Candidate]
}>()

const methods = [
  { value: 'grid' as const, label: 'Grid' },
  { value: 'random' as const, label: 'Random' },
  { value: 'de' as const, label: 'DE' },
  { value: 'tpe' as const, label: 'TPE' },
]

// ── Computed helpers for the new result structure ──────────────────
const strategies = computed(() => props.result?.rankedStrategies ?? [])

const bestCandidate = computed(() => strategies.value[0])

const bestScore = computed(() => getOverallScore(bestCandidate.value))

const bestResult = computed<CandidateResult>(() => bestCandidate.value?.result ?? {})

const regimeLabel = computed(() => {
  const r = props.result?.regime
  if (!r) return ''
  return r.label ?? r.regime ?? ''
})

function getOverallScore(candidate: Candidate | undefined): number {
  if (!candidate) return 0
  const s = candidate.score
  return typeof s === 'number' ? s : (s as StrategyScore).overallScore ?? 0
}

// Flatten nested overrides (indicatorParams/riskParams) into a flat tag-friendly map
function flatOverrides(overrides: Record<string, unknown>): Record<string, unknown> {
  if (!overrides) return {}
  const flat: Record<string, unknown> = {}
  for (const [key, val] of Object.entries(overrides)) {
    if (typeof val === 'object' && val !== null) {
      for (const [subKey, subVal] of Object.entries(val as Record<string, unknown>)) {
        flat[`${key}.${subKey}`] = subVal
      }
    } else {
      flat[key] = val
    }
  }
  return flat
}

// Elapsed time tracking
const startTime = ref<number>(Date.now())
const elapsedSec = ref(0)
let timer: ReturnType<typeof setInterval> | null = null

const formatElapsed = computed(() => {
  const sec = elapsedSec.value
  if (sec < 60) return `${sec}s`
  return `${Math.floor(sec / 60)}m ${sec % 60}s`
})

function startTimer() {
  startTime.value = Date.now()
  elapsedSec.value = 0
  timer = setInterval(() => {
    elapsedSec.value = Math.floor((Date.now() - startTime.value) / 1000)
  }, 1000)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

// Watch running state for timer
watch(() => props.running, (val) => {
  if (val) startTimer()
  else stopTimer()
}, { immediate: true })

onBeforeUnmount(() => stopTimer())

function formatPct(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${(value * 100).toFixed(2)}%`
}

function formatNum(value: number | null | undefined, decimals: number): string {
  if (value === null || value === undefined) return '—'
  return value.toFixed(decimals)
}

function metricColor(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'neutral'
  if (value > 0) return 'profit'
  if (value < 0) return 'loss'
  return 'neutral'
}
</script>

<style scoped>
.experiment-panel {
  padding: 16px;
  height: 100%;
  overflow-y: auto;
}

.panel-header {
  margin-bottom: 16px;
}

.panel-title {
  font-size: var(--font-size-lg, 16px);
  font-weight: 600;
  color: var(--color-foreground);
  margin: 0 0 4px;
}

.panel-desc {
  font-size: var(--font-size-sm, 13px);
  color: var(--color-muted-foreground);
  margin: 0;
}

.mode-selector {
  margin-bottom: 16px;
}

/* Structured section */
.structured-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.method-pills {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.method-pill {
  padding: 6px 14px;
  border-radius: 8px;
  border: 1px solid var(--color-border);
  background: var(--color-muted);
  color: var(--color-muted-foreground);
  font-size: var(--font-size-sm, 13px);
  cursor: pointer;
  transition: all 0.2s;
}

.method-pill:hover {
  background: var(--color-hover);
  color: var(--color-foreground);
}

.method-pill.active {
  background: var(--color-active);
  border-color: var(--color-active-border);
  color: var(--color-foreground);
}

/* AI section */
.ai-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--color-muted);
  border-radius: 8px;
  font-size: var(--font-size-sm, 13px);
  color: var(--color-card-foreground);
}

.feature-icon {
  font-size: 16px;
  color: var(--color-primary);
}

/* Running state */
.running-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}

.running-label {
  font-size: var(--font-size-sm, 13px);
  font-weight: 500;
  color: var(--color-foreground);
}

.running-elapsed {
  margin-left: auto;
  font-size: var(--font-size-xs, 12px);
  color: var(--color-muted-foreground);
}

.live-hint {
  margin-top: 12px;
  font-size: var(--font-size-sm, 13px);
  color: var(--color-muted-foreground);
  font-style: italic;
}

.round-scores {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.round-badge {
  padding: 3px 10px;
  border-radius: 8px;
  background: var(--color-muted);
  font-size: var(--font-size-xs, 12px);
  color: var(--color-primary);
  font-weight: 500;
}

/* Results state */
.results-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.best-candidate-card {
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 16px;
}

.best-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.best-label {
  font-size: var(--font-size-sm, 13px);
  font-weight: 600;
  color: var(--color-foreground);
}

.score-badge {
  padding: 4px 12px;
  border-radius: 8px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: var(--font-size-sm, 13px);
  font-weight: 700;
}

.best-metrics {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 14px;
}

.metric-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.metric-label {
  font-size: var(--font-size-xs, 12px);
  color: var(--color-muted-foreground);
}

.metric-value {
  font-size: var(--font-size-sm, 13px);
  font-weight: 600;
}

.metric-value.profit {
  color: var(--color-profit);
}

.metric-value.loss {
  color: var(--color-loss);
}

.metric-value.neutral {
  color: var(--color-foreground);
}

.best-actions {
  display: flex;
  gap: 8px;
}

/* Candidate list */
.candidate-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.candidate-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.candidate-card:hover {
  background: var(--color-hover);
  border-color: var(--color-active-border);
}

.candidate-rank {
  font-size: var(--font-size-xs, 12px);
  font-weight: 700;
  color: var(--color-muted-foreground);
  min-width: 24px;
}

.candidate-info {
  flex: 1;
  min-width: 0;
}

.candidate-name {
  font-size: var(--font-size-sm, 13px);
  font-weight: 500;
  color: var(--color-foreground);
  margin-bottom: 2px;
}

.candidate-metrics-row {
  font-size: var(--font-size-xs, 12px);
  color: var(--color-muted-foreground);
  margin-bottom: 4px;
}

.candidate-metrics-row .profit {
  color: var(--color-profit);
}

.candidate-metrics-row .loss {
  color: var(--color-loss);
}

.metric-sep {
  margin: 0 6px;
  opacity: 0.4;
}

.candidate-overrides {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.candidate-score {
  font-size: var(--font-size-lg, 16px);
  font-weight: 700;
  color: var(--color-primary);
}

/* No results state */
.no-results-card {
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 16px;
}

.no-results-msg {
  font-size: var(--font-size-sm, 13px);
  color: var(--color-muted-foreground);
  margin: 0 0 12px;
}

.round-errors {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
}

.round-error-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--font-size-xs, 12px);
}

.round-label {
  font-weight: 600;
  color: var(--color-foreground);
}

.round-error-text {
  color: var(--color-loss);
}

.regime-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--font-size-xs, 12px);
  color: var(--color-muted-foreground);
}

.regime-badge {
  margin-bottom: 12px;
  padding: 4px 10px;
  border-radius: 4px;
  background: var(--color-muted);
  font-size: var(--font-size-xs, 12px);
  color: var(--color-primary);
  font-weight: 500;
}
</style>
