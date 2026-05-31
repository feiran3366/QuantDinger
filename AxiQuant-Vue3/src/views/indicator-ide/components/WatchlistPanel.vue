<template>
  <div class="watchlist-panel">
    <div class="panel-search">
      <a-input
        v-model:value="searchQuery"
        :placeholder="t('indicatorIde.searchSymbol')"
        allow-clear
        size="small"
      >
        <template #prefix><SearchOutlined /></template>
      </a-input>
    </div>

    <div class="panel-list">
      <div v-if="!filteredItems.length" class="panel-empty">
        {{ t('common.noData') }}
      </div>
      <template v-else>
        <!-- Pinned section -->
        <div
          v-for="item in pinnedItems"
          :key="`${item.market}:${item.symbol}`"
          class="watchlist-row"
          :class="{ active: selectedKey === `${item.market}:${item.symbol}` }"
          @click="emit('select', item)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn pinned"
            @click.stop="emit('pin', item, false)"
          >
            <template #icon><PushpinFilled /></template>
          </a-button>
          <span class="wl-market-tag" :class="isCnEtf(item.symbol) ? 'wl-mkt-ETF' : 'wl-mkt-' + item.market">
            {{ marketLabel(item.market, item.symbol) }}
          </span>
          <span class="wl-symbol">{{ item.symbol }}</span>
          <span class="wl-name">{{ item.name || '' }}</span>
          <a-button
            type="text"
            size="small"
            class="wl-delete-btn"
            @click.stop="emit('remove', item)"
          >
            <template #icon><CloseOutlined /></template>
          </a-button>
        </div>

        <!-- Separator -->
        <div v-if="pinnedItems.length && unpinnedItems.length" class="pin-separator" />

        <!-- Unpinned section -->
        <div
          v-for="item in unpinnedItems"
          :key="`${item.market}:${item.symbol}`"
          class="watchlist-row"
          :class="{ active: selectedKey === `${item.market}:${item.symbol}` }"
          @click="emit('select', item)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn"
            @click.stop="emit('pin', item, true)"
          >
            <template #icon><PushpinOutlined /></template>
          </a-button>
          <span class="wl-market-tag" :class="isCnEtf(item.symbol) ? 'wl-mkt-ETF' : 'wl-mkt-' + item.market">
            {{ marketLabel(item.market, item.symbol) }}
          </span>
          <span class="wl-symbol">{{ item.symbol }}</span>
          <span class="wl-name">{{ item.name || '' }}</span>
          <a-button
            type="text"
            size="small"
            class="wl-delete-btn"
            @click.stop="emit('remove', item)"
          >
            <template #icon><CloseOutlined /></template>
          </a-button>
        </div>
      </template>
    </div>

    <div class="panel-footer">
      <a-button type="primary" size="small" block @click="emit('add')">
        <template #icon><PlusOutlined /></template>
        {{ t('indicatorIde.addSymbol') }}
      </a-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  SearchOutlined,
  PushpinOutlined,
  PushpinFilled,
  CloseOutlined,
  PlusOutlined,
} from '@ant-design/icons-vue'
import type { WatchlistItem } from '../composables/useWatchlist'

const props = defineProps<{
  items: WatchlistItem[]
  selectedKey: string
}>()

const emit = defineEmits<{
  select: [item: WatchlistItem]
  remove: [item: WatchlistItem]
  pin: [item: WatchlistItem, pinned: boolean]
  add: []
}>()

const { t } = useI18n()

const searchQuery = ref('')

function isCnEtf(symbol: string): boolean {
  const s = (symbol || '').trim()
  return /^\d{6}$/.test(s) && (s.startsWith('5') || s.startsWith('1'))
}

function marketLabel(m: string, symbol?: string): string {
  switch (m) {
    case 'CNStock': return (symbol && isCnEtf(symbol)) ? t('indicatorIde.marketETF') : 'A'
    case 'HKStock': return 'HK'
    case 'USStock': return 'US'
    default: return m.toUpperCase()
  }
}

const filteredItems = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return props.items
  return props.items.filter(i =>
    i.symbol.toLowerCase().includes(q) ||
    (i.name || '').toLowerCase().includes(q)
  )
})

const pinnedItems = computed(() =>
  filteredItems.value.filter(i => Number(i.pinned) === 1)
)

const unpinnedItems = computed(() =>
  filteredItems.value.filter(i => Number(i.pinned) !== 1)
)
</script>

<style scoped>
.watchlist-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-search {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.panel-list {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}

.panel-empty {
  padding: 32px 16px;
  text-align: center;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-sm);
}

.watchlist-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  cursor: pointer;
  transition: background 0.15s;
}

.watchlist-row:hover {
  background: var(--color-hover);
}

.watchlist-row.active {
  background: var(--color-active);
}

.wl-market-tag {
  display: inline-block;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 3px;
  font-weight: 600;
  min-width: 20px;
  text-align: center;
}

.wl-mkt-CNStock { background: #F59E0B; color: #000; }
.wl-mkt-HKStock { background: #ef4444; color: #fff; }
.wl-mkt-USStock { background: #3b82f6; color: #fff; }
.wl-mkt-ETF { background: #10b981; color: #fff; }

.wl-symbol {
  font-weight: 600;
  font-size: var(--font-size-sm);
  color: var(--color-foreground);
}

.wl-name {
  flex: 1;
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wl-delete-btn {
  display: none;
  color: var(--color-muted-foreground);
}

.watchlist-row:hover .wl-delete-btn {
  display: inline-flex;
}

.pin-btn {
  color: var(--color-muted-foreground);
}

.pin-btn.pinned {
  color: var(--color-primary);
}

.pin-separator {
  height: 1px;
  background: var(--color-border);
  margin: 4px 12px;
}

.panel-footer {
  padding: 8px 12px;
  border-top: 1px solid var(--color-border);
}
</style>