<template>
  <div class="backtest-results">
    <!-- Running state -->
    <div v-if="running" class="results-state running-state">
      <a-spin size="large" />
      <div class="state-text">
        <span class="state-title">{{ t('backtest.runningBacktest') }}</span>
        <span class="state-elapsed">{{ formatElapsed(elapsedSec) }}</span>
      </div>
    </div>

    <!-- Empty state -->
    <div v-else-if="!result" class="results-state empty-state">
      <LineChartOutlined class="empty-icon" />
      <span class="state-text">{{ t('backtest.emptyHint') }}</span>
    </div>

    <!-- Results -->
    <template v-else>
      <!-- Metric cards -->
      <div class="metrics-grid">
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.totalReturn') }}</div>
          <div class="metric-value" :class="valueColorClass(result.totalReturn ?? 0)">
            {{ formatPct(result.totalReturn ?? 0) }}
          </div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.maxDrawdown') }}</div>
          <div class="metric-value loss">
            {{ formatPct(result.maxDrawdown ?? 0) }}
          </div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.winRate') }}</div>
          <div class="metric-value" :class="valueColorClass((result.winRate ?? 0) - 50)">
            {{ formatPct(result.winRate ?? 0) }}
          </div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.profitFactor') }}</div>
          <div class="metric-value" :class="valueColorClass((result.profitFactor ?? 1) - 1)">
            {{ (result.profitFactor ?? 0).toFixed(2) }}
          </div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.tradeCount') }}</div>
          <div class="metric-value neutral">{{ result.tradeCount ?? result.totalTrades ?? 0 }}</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{{ t('backtest.sharpeRatio') }}</div>
          <div class="metric-value" :class="valueColorClass(result.sharpeRatio ?? 0)">
            {{ (result.sharpeRatio ?? 0).toFixed(2) }}
          </div>
        </div>
      </div>

      <!-- Equity curve -->
      <div class="equity-section">
        <div class="section-title">{{ t('backtest.equityCurve') }}</div>
        <div ref="chartRef" class="equity-chart" />
      </div>

      <!-- Trade table -->
      <div class="trades-section">
        <div class="section-title">{{ t('backtest.trades') }}</div>
        <a-table
          :data-source="result.trades ?? []"
          :columns="tradeColumns"
          :pagination="{ pageSize: 10, size: 'small' }"
          size="small"
          :scroll="{ x: 800 }"
          row-key="id"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'type'">
              <a-tag :color="record.type === 'long' ? 'red' : 'green'">
                {{ record.type === 'long' ? t('backtest.long') : t('backtest.short') }}
              </a-tag>
            </template>
            <template v-else-if="column.key === 'profit'">
              <span :class="valueColorClass(record.profit ?? 0)">
                {{ (record.profit ?? 0) >= 0 ? '+' : '' }}{{ (record.profit ?? 0).toFixed(2) }}
              </span>
            </template>
            <template v-else-if="column.key === 'entryPrice' || column.key === 'exitPrice'">
              {{ (record[column.key] ?? 0).toFixed(4) }}
            </template>
            <template v-else-if="column.key === 'balance'">
              {{ (record.balance ?? 0).toFixed(2) }}
            </template>
          </template>
        </a-table>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { LineChartOutlined } from '@ant-design/icons-vue'
import * as echarts from 'echarts'
import type { BacktestResult } from '@/api/indicator'

const { t } = useI18n()

const props = defineProps<{
  result: BacktestResult | null
  running: boolean
  elapsedSec: number
}>()

const chartRef = ref<HTMLElement | null>(null)
let chartInstance: echarts.ECharts | null = null

const tradeColumns = [
  { title: t('backtest.type'), key: 'type', dataIndex: 'type', width: 70 },
  { title: t('backtest.entryTime'), key: 'entryTime', dataIndex: 'entryTime', width: 140 },
  { title: t('backtest.entryPrice'), key: 'entryPrice', dataIndex: 'entryPrice', width: 100 },
  { title: t('backtest.exitTime'), key: 'exitTime', dataIndex: 'exitTime', width: 140 },
  { title: t('backtest.exitPrice'), key: 'exitPrice', dataIndex: 'exitPrice', width: 100 },
  { title: t('backtest.profit'), key: 'profit', dataIndex: 'profit', width: 100 },
  { title: t('backtest.balance'), key: 'balance', dataIndex: 'balance', width: 110 },
  { title: t('backtest.exitTag'), key: 'exitTag', dataIndex: 'exitTag', width: 90 },
]

function formatElapsed(sec: number): string {
  if (sec < 60) return `${sec.toFixed(0)}s`
  return `${Math.floor(sec / 60)}m ${Math.round(sec % 60)}s`
}

function formatPct(value: number | undefined | null): string {
  return `${(value ?? 0).toFixed(2)}%`
}

function valueColorClass(value: number): string {
  if (value > 0) return 'profit'
  if (value < 0) return 'loss'
  return 'neutral'
}

function buildChartOption(data: Array<{ time: string; value: number }>): echarts.EChartsOption {
  return {
    backgroundColor: 'transparent',
    textStyle: { color: '#94A3B8' },
    grid: { top: 20, right: 20, bottom: 60, left: 70, containLabel: false },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#1E293B',
      borderColor: '#334155',
      textStyle: { color: '#F8FAFC' },
    },
    xAxis: {
      type: 'category',
      data: data.map((d) => d.time),
      axisLine: { lineStyle: { color: '#334155' } },
      axisLabel: { color: '#94A3B8', fontSize: 10, rotate: 30 },
    },
    yAxis: {
      type: 'value',
      axisLine: { lineStyle: { color: '#334155' } },
      splitLine: { lineStyle: { color: '#334155', opacity: 0.3 } },
      axisLabel: { color: '#94A3B8', fontSize: 11 },
    },
    series: [
      {
        type: 'line',
        smooth: true,
        data: data.map((d) => d.value),
        lineStyle: { color: '#F59E0B', width: 2 },
        itemStyle: { color: '#F59E0B' },
        showSymbol: false,
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(245,158,11,0.3)' },
              { offset: 1, color: 'rgba(245,158,11,0)' },
            ],
          },
        },
      },
    ],
  }
}

function renderChart(): void {
  if (!chartRef.value || !props.result?.equityCurve?.length) return

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }
  chartInstance.setOption(buildChartOption(props.result.equityCurve))
}

function handleResize(): void {
  chartInstance?.resize()
}

watch(
  () => [props.result, props.running] as const,
  ([res, running]) => {
    if (res && !running) {
      nextTick(() => {
        renderChart()
      })
    }
  },
  { flush: 'post' },
)

onMounted(() => {
  window.addEventListener('resize', handleResize)
  if (props.result) {
    nextTick(renderChart)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<style scoped>
.backtest-results {
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 16px;
  min-height: 200px;
}

.results-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 40px 0;
}

.running-state .state-text {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.state-title {
  font-size: var(--font-size-sm);
  color: var(--color-foreground);
}

.state-elapsed {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
}

.empty-state .empty-icon {
  font-size: 36px;
  color: var(--color-muted-foreground);
}

.empty-state .state-text {
  font-size: var(--font-size-sm);
  color: var(--color-muted-foreground);
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-bottom: 16px;
}

.metric-card {
  background: var(--color-muted);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  padding: 10px 12px;
}

.metric-label {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  margin-bottom: 4px;
}

.metric-value {
  font-size: var(--font-size-lg);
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

.section-title {
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-foreground);
  margin-bottom: 10px;
}

.equity-section {
  margin-bottom: 16px;
}

.equity-chart {
  width: 100%;
  height: 280px;
  min-height: 280px;
}

.trades-section {
  margin-top: 8px;
}
</style>
