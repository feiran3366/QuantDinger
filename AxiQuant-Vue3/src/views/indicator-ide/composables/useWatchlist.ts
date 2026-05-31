import { ref } from 'vue'
import request from '@/api/request'

export interface WatchlistItem {
  symbol: string
  market: string
  name?: string
  pinned?: number
}

export function useWatchlist() {
  const watchlist = ref<WatchlistItem[]>([])
  const selectedWatchlistKey = ref<string>('')
  const symbol = ref('')
  const market = ref('CNStock')
  const timeframe = ref('1D')
  const loadingWatchlist = ref(false)

  async function loadWatchlist() {
    loadingWatchlist.value = true
    try {
      const res = await request.get('/market/watchlist/get')
      watchlist.value = Array.isArray(res) ? res : []
      if (watchlist.value.length > 0 && !selectedWatchlistKey.value) {
        selectWatchlistItem(`${watchlist.value[0].market}:${watchlist.value[0].symbol}`)
      }
    } catch { /* silent */ } finally {
      loadingWatchlist.value = false
    }
  }

  function selectWatchlistItem(key: string) {
    if (key === '__add__') return
    selectedWatchlistKey.value = key
    const [m, s] = key.split(':')
    market.value = m
    symbol.value = s
  }

  function isCnEtf(symbol: string): boolean {
    const s = (symbol || '').trim()
    return /^\d{6}$/.test(s) && (s.startsWith('5') || s.startsWith('1'))
  }

  function marketLabel(m: string, symbol?: string): string {
    switch (m) {
      case 'CNStock': return (symbol && isCnEtf(symbol)) ? 'ETF' : 'A'
      case 'HKStock': return 'HK'
      case 'USStock': return 'US'
      default: return m.toUpperCase()
    }
  }

  async function addToWatchlist(item: WatchlistItem) {
    try {
      await request.post('/market/watchlist/add', item)
      await loadWatchlist()
      selectWatchlistItem(`${item.market}:${item.symbol}`)
    } catch { /* silent */ }
  }

  async function searchSymbols(query: string, marketFilter: string): Promise<WatchlistItem[]> {
    try {
      const res = await request.get('/market/symbols/search', {
        params: { keyword: query, market: marketFilter, limit: 20 },
      })
      return Array.isArray(res) ? res : []
    } catch {
      return []
    }
  }

  async function removeFromWatchlist(m: string, s: string) {
    try {
      await request.post('/market/watchlist/remove', { market: m, symbol: s })
      watchlist.value = watchlist.value.filter(
        w => !(w.market === m && w.symbol === s)
      )
      if (selectedWatchlistKey.value === `${m}:${s}`) {
        selectedWatchlistKey.value = ''
      }
    } catch { /* silent */ }
  }

  async function pinWatchlistItem(m: string, s: string, pinned: boolean) {
    try {
      await request.post('/market/watchlist/pin', { market: m, symbol: s, pinned: pinned ? 1 : 0 })
      await loadWatchlist()
    } catch { /* silent */ }
  }

  return {
    watchlist,
    selectedWatchlistKey,
    symbol,
    market,
    timeframe,
    loadingWatchlist,
    loadWatchlist,
    selectWatchlistItem,
    marketLabel,
    isCnEtf,
    addToWatchlist,
    removeFromWatchlist,
    pinWatchlistItem,
    searchSymbols,
  }
}
