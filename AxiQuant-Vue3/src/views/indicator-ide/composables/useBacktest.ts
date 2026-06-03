import { ref, computed } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import {
  runBacktest as apiRunBacktest,
  type BacktestParams,
  type BacktestResult,
  type BacktestTrade,
  type BacktestTradeEvent,
} from '@/api/indicator'

const EXIT_TAG_MAP: Record<string, string> = {
  close_long: 'signal',
  close_short: 'signal',
  close_long_stop: 'stop-loss',
  close_short_stop: 'stop-loss',
  close_long_trailing: 'trailing',
  close_short_trailing: 'trailing',
  close_long_profit: 'take-profit',
  close_short_profit: 'take-profit',
  liquidation: 'liquidation',
}

function pairTradeEvents(events: BacktestTradeEvent[]): BacktestTrade[] {
  const trades: BacktestTrade[] = []
  let pendingOpen: BacktestTradeEvent | null = null
  let id = 1

  for (const ev of events) {
    if (ev.type === 'open_long' || ev.type === 'open_short') {
      pendingOpen = ev
    } else if (pendingOpen) {
      trades.push({
        id: id++,
        type: pendingOpen.type === 'open_long' ? 'long' : 'short',
        entryTime: pendingOpen.time,
        entryPrice: pendingOpen.price,
        exitTime: ev.time,
        exitPrice: ev.price,
        profit: ev.profit,
        balance: ev.balance,
        exitTag: EXIT_TAG_MAP[ev.type] ?? ev.type,
      })
      pendingOpen = null
    }
  }
  return trades
}

export function useBacktest() {
  const { t } = useI18n()

  const running = ref(false)
  const result = ref<BacktestResult | null>(null)
  const elapsedSec = ref(0)
  let elapsedTimer: ReturnType<typeof setInterval> | null = null

  const startDate = ref('')
  const endDate = ref('')
  const initialCapital = ref(100000)
  const leverage = ref(1)
  const commission = ref(0.0003)
  const slippage = ref(0.0001)
  const tradeDirection = ref<'long' | 'short' | 'both'>('long')
  const enableMtf = ref(false)

  const hasResult = computed(() => result.value !== null)

  function startTimer() {
    elapsedSec.value = 0
    elapsedTimer = setInterval(() => { elapsedSec.value++ }, 1000)
  }

  function stopTimer() {
    if (elapsedTimer) {
      clearInterval(elapsedTimer)
      elapsedTimer = null
    }
  }

  async function run(code: string, symbol: string, market: string, timeframe: string, strategyConfig?: Record<string, unknown>) {
    if (!code || !symbol) return

    running.value = true
    startTimer()

    try {
      const params: BacktestParams = {
        indicatorCode: code,
        symbol,
        market,
        timeframe,
        startDate: startDate.value,
        endDate: endDate.value,
        initialCapital: initialCapital.value,
        leverage: leverage.value,
        commission: commission.value,
        slippage: slippage.value,
        tradeDirection: tradeDirection.value,
        enableMtf: enableMtf.value,
        strategyConfig,
      }
      const res = await apiRunBacktest(params)
      // After axios interceptor unwraps envelope, res = body.data = { runId, result: {...} }
      const raw = res as unknown as Record<string, unknown>
      const backtestData = (raw.result ?? raw) as BacktestResult & { trades: BacktestTradeEvent[] }
      const runId = raw.runId as string | undefined
      // Backend returns flat trade events; pair them into round-trip trades
      const pairedTrades = pairTradeEvents(backtestData.trades ?? [])
      result.value = { ...backtestData, trades: pairedTrades, runId }
      message.success(t('indicatorIde.backtestComplete'))
    } catch (e: unknown) {
      console.error('[useBacktest] error:', e)
      message.error(t('indicatorIde.backtestFailed'))
    } finally {
      running.value = false
      stopTimer()
    }
  }

  function applyDatePreset(key: string) {
    const now = new Date()
    const end = now.toISOString().slice(0, 10)
    endDate.value = end

    const d = new Date(now)
    switch (key) {
      case '1M': d.setMonth(d.getMonth() - 1); break
      case '3M': d.setMonth(d.getMonth() - 3); break
      case '6M': d.setMonth(d.getMonth() - 6); break
      case '1Y': d.setFullYear(d.getFullYear() - 1); break
      case '2Y': d.setFullYear(d.getFullYear() - 2); break
      case '3Y': d.setFullYear(d.getFullYear() - 3); break
      case 'YTD': d.setMonth(0); d.setDate(1); break
    }
    startDate.value = d.toISOString().slice(0, 10)
  }

  function fmtElapsed(sec: number): string {
    const m = Math.floor(sec / 60)
    const s = sec % 60
    return m > 0 ? `${m}m ${s}s` : `${s}s`
  }

  return {
    running,
    result,
    hasResult,
    elapsedSec,
    startDate,
    endDate,
    initialCapital,
    leverage,
    commission,
    slippage,
    tradeDirection,
    enableMtf,
    run,
    applyDatePreset,
    fmtElapsed,
  }
}
