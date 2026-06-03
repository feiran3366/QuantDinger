<template>
  <div class="kline-chart-root">
    <div class="indicator-toolbar">
      <div
        v-for="ind in presetIndicators"
        :key="ind.name"
        class="indicator-btn"
        :class="{ active: isPresetActive(ind.name) }"
        @click="togglePreset(ind.name)"
      >
        {{ ind.shortName }}
      </div>
    </div>
    <div ref="chartContainer" class="kline-chart-container"></div>
    <div v-if="loading" class="chart-overlay">
      <a-spin size="large" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, shallowRef, nextTick } from 'vue'
import { init, dispose, registerIndicator, registerOverlay } from 'klinecharts'
import type { Chart, KLineData, Period } from 'klinecharts'
import { message } from 'ant-design-vue'
import { getKline, callIndicator } from '@/api/indicator'
import type { PlotData, SignalData } from '@/api/indicator'

interface ActiveIndicator {
  id: number
  code: string
  name: string
}

const props = defineProps<{
  symbol: string
  market: string
  timeframe: string
  activeIndicators: ActiveIndicator[]
  userId: number
}>()

const emit = defineEmits<{
  'indicator-toggle': [id: number, visible: boolean]
}>()

const chartContainer = ref<HTMLElement | null>(null)
const chartInstance = shallowRef<Chart | null>(null)
const loading = ref(false)
const rawBars = ref<Record<string, unknown>[]>([])

const activePresets = ref<Set<string>>(new Set())

// Track signal overlay IDs per indicator for cleanup on removal
const signalOverlayIds = ref<Map<number, string[]>>(new Map())

// ── Register signalTag overlay (once at module scope) ────────────────
// 买入: 红色▲向上箭头(在K线下方)  卖出: 绿色▼向下箭头(在K线上方)
interface SignalTagExtendData {
  signalType: 'buy' | 'sell'
}
registerOverlay<SignalTagExtendData>({
  name: 'signalTag',
  createPointFigures: ({ coordinates, overlay }) => {
    if (!coordinates?.length) return []
    const { x, y } = coordinates[0]
    const signalType = overlay.extendData?.signalType ?? 'buy'

    // 箭头尺寸与间距
    const ARROW_W = 7       // half-width of arrow base
    const ARROW_H = 12      // arrow height (larger → more visible)
    const GAP = 8            // gap between arrow tip and K-line point
    const STEM_W = 3        // half-width of stem
    const STEM_H = 4        // stem length below/above arrow base

    // 买入 ▲ — 红色(#EF4444)实心三角+短竖线，在K线下方
    // 卖出 ▼ — 绿色(#22C55E)实心三角+短竖线，在K线上方
    const color = signalType === 'buy' ? '#EF4444' : '#22C55E'
    const borderColor = signalType === 'buy' ? '#B91C1C' : '#15803D'

    if (signalType === 'buy') {
      // 向上箭头: 尖端在下（朝上指），底部在上，下方有短竖线连接
      // tip 朝上 → y 值更小
      const tipY = y + GAP
      const baseY = tipY + ARROW_H
      const stemBottomY = baseY + STEM_H

      return [
        // 三角箭头 ▲
        {
          type: 'polygon',
          attrs: {
            coordinates: [
              { x, y: tipY },
              { x: x - ARROW_W, y: baseY },
              { x: x + ARROW_W, y: baseY },
            ],
          },
          styles: { style: 'fill', color, borderColor, borderSize: 1 },
        },
        // 短竖线 stem
        {
          type: 'line',
          attrs: { coordinates: [{ x, y: baseY }, { x, y: stemBottomY }] },
          styles: { color, size: 2 },
        },
      ]
    } else {
      // 向下箭头: 尖端在上（朝下指），底部在下，上方有短竖线连接
      // tip 朝下 → y 值更大
      const tipY = y - GAP
      const baseY = tipY - ARROW_H
      const stemTopY = baseY - STEM_H

      return [
        // 三角箭头 ▼
        {
          type: 'polygon',
          attrs: {
            coordinates: [
              { x: x - ARROW_W, y: baseY },
              { x: x + ARROW_W, y: baseY },
              { x, y: tipY },
            ],
          },
          styles: { style: 'fill', color, borderColor, borderSize: 1 },
        },
        // 竖线 stem
        {
          type: 'line',
          attrs: { coordinates: [{ x, y: baseY }, { x, y: stemTopY }] },
          styles: { color, size: 2 },
        },
      ]
    }
  },
})

// ── Helper: sanitize plot key (klinecharts needs JS-identifier keys) ──
function sanitizePlotKey(name: string): string {
  return name.replace(/[^a-zA-Z0-9_]/g, '_').replace(/^_+/, '')
}

const presetIndicators = [
  { name: 'MA', shortName: 'MA', paneId: 'candle_pane' },
  { name: 'EMA', shortName: 'EMA', paneId: 'candle_pane' },
  { name: 'BOLL', shortName: 'BOLL', paneId: 'candle_pane' },
  { name: 'VOL', shortName: 'VOL', paneId: null },
  { name: 'MACD', shortName: 'MACD', paneId: null },
  { name: 'RSI', shortName: 'RSI', paneId: null },
  { name: 'KDJ', shortName: 'KDJ', paneId: null },
  { name: 'CCI', shortName: 'CCI', paneId: null },
]

const darkStyles = {
  grid: {
    show: true,
    horizontal: { color: 'rgba(51, 65, 85, 0.3)' },
    vertical: { color: 'rgba(51, 65, 85, 0.3)' },
  },
  candle: {
    type: 'candle_solid' as const,
    bar: {
      upColor: '#EF4444',
      downColor: '#22C55E',
      noChangeColor: '#94A3B8',
      upBorderColor: '#EF4444',
      downBorderColor: '#22C55E',
      noChangeBorderColor: '#94A3B8',
      upWickColor: '#EF4444',
      downWickColor: '#22C55E',
      noChangeWickColor: '#94A3B8',
    },
    priceMark: {
      show: true,
      high: { color: '#94A3B8' },
      low: { color: '#94A3B8' },
      last: { upColor: '#EF4444', downColor: '#22C55E' },
    },
  },
  indicator: { ohlc: { upColor: '#EF4444', downColor: '#22C55E' } },
  xAxis: {
    axisLine: { color: '#334155' },
    tickLine: { color: '#334155' },
    tickText: { color: '#94A3B8' },
  },
  yAxis: {
    axisLine: { color: '#334155' },
    tickLine: { color: '#334155' },
    tickText: { color: '#94A3B8' },
  },
  crosshair: {
    horizontal: { line: { color: '#475569' } },
    vertical: { line: { color: '#475569' } },
  },
  separator: { color: '#334155' },
}

function isPresetActive(name: string): boolean {
  return activePresets.value.has(name)
}

function togglePreset(name: string): void {
  const chart = chartInstance.value
  if (!chart) return

  if (activePresets.value.has(name)) {
    chart.removeIndicator({ name })
    activePresets.value.delete(name)
  } else {
    const preset = presetIndicators.find((p) => p.name === name)
    if (preset?.paneId === 'candle_pane') {
      chart.createIndicator(name, { pane: { id: 'candle_pane' } })
    } else {
      chart.createIndicator(name)
    }
    activePresets.value.add(name)
  }
}

function timeframeToPeriod(tf: string): Period {
  const map: Record<string, Period> = {
    '1m': { type: 'minute', span: 1 },
    '5m': { type: 'minute', span: 5 },
    '15m': { type: 'minute', span: 15 },
    '30m': { type: 'minute', span: 30 },
    '1H': { type: 'hour', span: 1 },
    '4H': { type: 'hour', span: 4 },
    '1D': { type: 'day', span: 1 },
    '1W': { type: 'week', span: 1 },
  }
  return map[tf] || { type: 'day', span: 1 }
}

const PAGE_SIZE = 300

// ── Deduplicate and sort raw bars by time ────────────────────────
function dedupeAndSortBars(bars: Record<string, unknown>[]): Record<string, unknown>[] {
  const seen = new Set<number>()
  const deduped: Record<string, unknown>[] = []
  for (const bar of bars) {
    const t = Number(bar.time || bar.timestamp || 0)
    if (!seen.has(t)) {
      seen.add(t)
      deduped.push(bar)
    }
  }
  deduped.sort((a, b) => Number(a.time || a.timestamp || 0) - Number(b.time || b.timestamp || 0))
  return deduped
}

// ── Load K-line data with incremental scrolling ────────────
//
// klinecharts terminology:
//   'init'    → initial load (latest bars, no before_time)
//   'forward' → load history BEFORE earliest bar (prepend left)
//   'backward'→ load new data AFTER latest bar  (append right, not used for historical charts)
//
// The backend supports `before_time` (fetch bars older than a timestamp).
// Mapping: init → no before_time, forward → before_time=earliest ts, backward → empty response.
//
// IMPORTANT: setDataLoader / setSymbol / setPeriod all call resetData() → _processDataLoad("init").
// Calling them sequentially fires 3 identical init HTTP requests.  Fix: unset the dataLoader
// first so intermediate resetData() calls find no loader and skip getBars; then set the loader
// last to trigger the single init request.

let currentLoadVersion = 0

async function loadKlineData(): Promise<void> {
  const chart = chartInstance.value
  if (!chart || !props.symbol) return

  loading.value = true
  rawBars.value = []

  // Track the current load version so stale async callbacks from a previous
  // load cycle are silently discarded.
  const loadVersion = ++currentLoadVersion

  try {
    // 1) Set a no-op data loader so subsequent resetData() calls from
    //    setSymbol / setPeriod don't trigger real HTTP requests.
    //    The no-op immediately tells klinecharts "no data, no more to load".
    chart.setDataLoader({
      getBars: (params) => { params.callback([], false) },
    })

    // 2) Set symbol & period (these call resetData, but with no loader → no HTTP request)
    chart.setSymbol({ ticker: props.symbol, pricePrecision: 2, volumePrecision: 0 })
    chart.setPeriod(timeframeToPeriod(props.timeframe))

    // 3) Set data loader LAST — triggers the single init HTTP request
    chart.setDataLoader({
      getBars: async (params) => {
        const { type, timestamp, callback } = params

        // Discard stale callbacks from a previous loadKlineData cycle
        if (loadVersion !== currentLoadVersion) {
          callback([], false)
          return
        }

        try {
          // Map klinecharts direction to backend before_time
          let beforeTime: number | undefined
          if (type === 'forward' && timestamp) {
            // 'forward' = historical data before the earliest bar
            // klinecharts sends timestamp in ms; backend expects seconds
            beforeTime = Math.floor(timestamp / 1000)
          } else if (type === 'backward') {
            // 'backward' = new data after the latest bar (real-time feed).
            // Backend doesn't support after_time, and we have no real-time
            // WebSocket, so return empty to tell klinecharts there's nothing newer.
            callback([], false)
            return
          }
          // 'init' → no beforeTime → fetch latest data

          const bars = await getKline(
            props.symbol, props.market, props.timeframe,
            beforeTime, PAGE_SIZE,
          )

          if (bars.length === 0) {
            callback([], false)
            return
          }

          // Convert to klinecharts format
          const klineData: KLineData[] = bars.map((bar) => ({
            timestamp: (bar.time || bar.timestamp || 0) * 1000,
            open: bar.open,
            high: bar.high,
            low: bar.low,
            close: bar.close,
            volume: bar.volume,
          }))

          // Accumulate raw bars for indicator overlay lookups
          const mappedBars = bars.map((bar) => ({
            time: bar.time || bar.timestamp || 0,
            open: bar.open,
            high: bar.high,
            low: bar.low,
            close: bar.close,
            volume: bar.volume,
          }))
          rawBars.value = dedupeAndSortBars([...rawBars.value, ...mappedBars])

          // more flags:
          //   forward  = true as long as we received ANY data.  The backend may
          //             return fewer than PAGE_SIZE bars after filtering overlap
          //             (e.g. Tencent end_date returns 300 but filter_and_limit
          //             removes 1 overlapping bar → 299 < 300 → old code set
          //             forward=false, breaking incremental loading).
          //             Using bars.length > 0 means "keep loading until the
          //             backend genuinely returns 0 bars (no more history)."
          //   backward = false (no real-time data feed)
          const more = { forward: bars.length > 0, backward: false }
          callback(klineData, more)
        } catch {
          callback([], false)
        }
      },
    })
  } catch (e: unknown) {
    message.error(e instanceof Error ? e.message : 'Failed to load K-line data')
  } finally {
    loading.value = false
  }
}

// ── Render signal overlays on the candle pane ──────────────────────
function renderSignals(indicatorId: number, signals: SignalData[]): void {
  const chart = chartInstance.value
  if (!chart) return

  const overlayIds: string[] = []

  for (const signal of signals) {
    for (let i = 0; i < signal.data.length; i++) {
      const value = signal.data[i]
      if (value === null || value === undefined) continue

      const bar = rawBars.value[i]
      if (!bar) continue

      const overlayId = chart.createOverlay({
        name: 'signalTag',
        points: [{ timestamp: Number(bar.time || bar.timestamp || 0) * 1000, value }],
        extendData: { signalType: signal.type as 'buy' | 'sell' },
        lock: true,
      })
      if (overlayId) overlayIds.push(overlayId as string)
    }
  }

  signalOverlayIds.value.set(indicatorId, overlayIds)
}

// ── Apply custom indicator: structured plots + signals ────────────
async function applyCustomIndicator(indicator: ActiveIndicator): Promise<void> {
  const chart = chartInstance.value
  if (!chart || rawBars.value.length === 0) return

  try {
    const result = await callIndicator(indicator.id, rawBars.value)

    // ── NEW PATH: structured plots/signals from output dict ──────
    if (result.plots?.length) {
      const nonOverlayPlots = result.plots.filter((p) => !p.overlay)
      const overlayPlots = result.plots.filter((p) => p.overlay)

      // Register non-overlay plots as a pane indicator (separate sub-chart)
      if (nonOverlayPlots.length) {
        const paneName = `CUSTOM_${indicator.id}`
        const figures = nonOverlayPlots.map((p) => ({
          key: sanitizePlotKey(p.name),
          title: p.name,
          type: p.type || 'line',
        }))

        registerIndicator({
          name: paneName,
          shortName: indicator.name,
          figures,
          calc: () => {
            return rawBars.value.map((_, i) => {
              const point: Record<string, number | null> = {}
              for (const p of nonOverlayPlots) {
                const key = sanitizePlotKey(p.name)
                point[key] = i < p.data.length ? (p.data[i] ?? null) : null
              }
              return point
            })
          },
        })
        chart.createIndicator(paneName)
      }

      // Register overlay plots on the main candle pane
      for (const p of overlayPlots) {
        const overlayName = `CUSTOM_OVERLAY_${indicator.id}_${sanitizePlotKey(p.name)}`
        const key = sanitizePlotKey(p.name)

        registerIndicator({
          name: overlayName,
          shortName: p.name,
          figures: [{ key, title: p.name, type: p.type || 'line' }],
          calc: () => {
            return rawBars.value.map((_, i) => ({
              [key]: i < p.data.length ? (p.data[i] ?? null) : null,
            }))
          },
        })
        chart.createIndicator(overlayName, { pane: { id: 'candle_pane' } })
      }
    } else {
      // ── FALLBACK: legacy column-based rendering ───────────────
      const baseColumns = new Set(['time', 'timestamp', 'open', 'high', 'low', 'close', 'volume'])
      const indicatorColumns = result.columns.filter((c) => !baseColumns.has(c))

      if (indicatorColumns.length === 0) {
        message.error(`${indicator.name}: no output columns`)
        return
      }

      const customName = `CUSTOM_${indicator.id}`
      const figures = indicatorColumns.map((col) => ({
        key: col,
        title: col,
        type: 'line' as const,
      }))

      registerIndicator({
        name: customName,
        shortName: indicator.name,
        figures,
        calc: () => {
          return result.df.map((row) => {
            const point: Record<string, number> = {}
            for (const col of indicatorColumns) {
              point[col] = Number(row[col]) || 0
            }
            return point
          })
        },
      })
      chart.createIndicator(customName)
    }

    // ── Render signal overlays ──────────────────────────────────
    if (result.signals?.length) {
      renderSignals(indicator.id, result.signals)
    }

    emit('indicator-toggle', indicator.id, true)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Indicator execution failed'
    message.error(`${indicator.name}: ${msg}`)
  }
}

function removeCustomIndicator(indicatorId: number): void {
  const chart = chartInstance.value
  if (!chart) return

  // Remove pane indicator
  chart.removeIndicator({ name: `CUSTOM_${indicatorId}` })

  // Remove overlay-on-main-pane indicators for this indicatorId
  const activeIndicators = chart.getIndicators()
  for (const ind of activeIndicators) {
    if (ind.name.startsWith(`CUSTOM_OVERLAY_${indicatorId}_`)) {
      chart.removeIndicator({ name: ind.name })
    }
  }

  // Remove signal overlays
  const ids = signalOverlayIds.value.get(indicatorId) ?? []
  for (const id of ids) {
    chart.removeOverlay({ id })
  }
  signalOverlayIds.value.delete(indicatorId)

  emit('indicator-toggle', indicatorId, false)
}

function initChart(): void {
  if (!chartContainer.value) return

  chartInstance.value = init(chartContainer.value, {
    styles: darkStyles,
  })
}

watch(
  () => [props.symbol, props.market, props.timeframe],
  () => {
    loadKlineData()
  }
)

watch(
  () => props.activeIndicators,
  (newIndicators, oldIndicators) => {
    const oldIds = new Set((oldIndicators ?? []).map((i) => i.id))
    const newIds = new Set(newIndicators.map((i) => i.id))

    for (const ind of newIndicators) {
      if (!oldIds.has(ind.id)) {
        applyCustomIndicator(ind)
      }
    }

    for (const ind of oldIndicators ?? []) {
      if (!newIds.has(ind.id)) {
        removeCustomIndicator(ind.id)
      }
    }
  },
  { deep: true }
)

onMounted(async () => {
  await nextTick()
  initChart()
  // Enable VOL indicator by default
  const chart = chartInstance.value
  if (chart) {
    chart.createIndicator('VOL')
    activePresets.value.add('VOL')
  }
  loadKlineData()
})

onBeforeUnmount(() => {
  if (chartContainer.value) {
    dispose(chartContainer.value)
  }
  chartInstance.value = null
})
</script>

<style scoped>
.kline-chart-root {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  flex: 1;
  min-height: 0;
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  overflow: hidden;
}

.indicator-toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.indicator-btn {
  padding: 4px 10px;
  font-size: 12px;
  color: var(--color-muted-foreground);
  background: transparent;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  cursor: pointer;
  user-select: none;
  transition: all 0.2s;
}

.indicator-btn:hover {
  color: var(--color-foreground);
  border-color: var(--color-foreground);
}

.indicator-btn.active {
  color: var(--color-foreground);
  background: var(--color-active);
  border-color: var(--color-active-border);
}

.kline-chart-container {
  flex: 1;
  min-height: 0;
}

.chart-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.4);
  z-index: 10;
}
</style>
