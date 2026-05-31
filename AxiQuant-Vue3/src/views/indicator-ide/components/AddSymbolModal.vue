<template>
  <a-modal
    :open="open"
    :title="t('indicatorIde.addSymbolTitle')"
    :footer="null"
    @cancel="emit('close')"
  >
    <div class="add-symbol-form">
      <a-radio-group v-model:value="market" class="market-tabs">
        <a-radio-button value="CNStock">{{ t('indicatorIde.marketAStock') }}</a-radio-button>
        <a-radio-button value="HKStock">{{ t('indicatorIde.marketHKStock') }}</a-radio-button>
        <a-radio-button value="USStock">{{ t('indicatorIde.marketUSStock') }}</a-radio-button>
      </a-radio-group>

      <a-input
        v-model:value="keyword"
        :placeholder="t('indicatorIde.searchSymbol')"
        allow-clear
        class="search-input"
        @input="debouncedSearch"
      >
        <template #prefix>
          <SearchOutlined />
        </template>
      </a-input>

      <div class="results-list">
        <a-spin v-if="searching" class="results-spin" />
        <div v-else-if="!results.length && keyword.trim()" class="empty-results">
          {{ t('common.noData') }}
        </div>
        <div v-else-if="!keyword.trim()" class="empty-results">
          {{ t('indicatorIde.searchSymbolHint') }}
        </div>
        <div
          v-for="item in results"
          :key="item.symbol"
          class="result-item"
          @click="handleSelect(item)"
        >
          <span v-if="market === 'CNStock'" class="result-type-tag" :class="item.stype === 'ETF' ? 'type-etf' : 'type-stock'">
            {{ item.stype === 'ETF' ? t('indicatorIde.marketETF') : t('indicatorIde.marketAStock') }}
          </span>
          <span class="symbol-code">{{ item.symbol }}</span>
          <span class="symbol-name">{{ item.name }}</span>
        </div>
      </div>
    </div>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { SearchOutlined } from '@ant-design/icons-vue'
import request from '@/api/request'

interface SymbolItem {
  symbol: string
  market: string
  name: string
  stype?: string
}

defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
  add: [item: SymbolItem]
}>()

const { t } = useI18n()

const market = ref('CNStock')
const keyword = ref('')
const results = ref<SymbolItem[]>([])
const searching = ref(false)

let debounceTimer: ReturnType<typeof setTimeout> | null = null

function debouncedSearch() {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    doSearch()
  }, 300)
}

async function doSearch() {
  const kw = keyword.value.trim()
  if (!kw) {
    results.value = []
    return
  }
  searching.value = true
  try {
    const res = await request.get('/market/symbols/search', {
      params: { market: market.value, keyword: kw, limit: 20 },
    })
    results.value = Array.isArray(res) ? res : []
  } catch {
    results.value = []
  } finally {
    searching.value = false
  }
}

watch(market, () => {
  if (keyword.value.trim()) doSearch()
})

function handleSelect(item: SymbolItem): void {
  emit('add', { symbol: item.symbol, market: market.value, name: item.name })
}
</script>

<style scoped>
.add-symbol-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.market-tabs {
  display: flex;
  justify-content: center;
}

.search-input {
  width: 100%;
}

.results-list {
  max-height: 300px;
  min-height: 120px;
  overflow-y: auto;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  position: relative;
}

.results-spin {
  display: flex;
  justify-content: center;
  padding: 32px 0;
}

.empty-results {
  padding: 24px;
  text-align: center;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-sm);
}

.result-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  cursor: pointer;
  transition: background 0.2s;
}

.result-item:hover {
  background: var(--color-hover);
}

.result-item + .result-item {
  border-top: 1px solid var(--color-border);
}

.symbol-code {
  font-weight: 600;
  color: var(--color-foreground);
  font-size: var(--font-size-sm);
  min-width: 70px;
}

.symbol-name {
  color: var(--color-muted-foreground);
  font-size: var(--font-size-xs);
}

.result-type-tag {
  display: inline-block;
  font-size: 10px;
  font-weight: 600;
  padding: 0 4px;
  border-radius: 3px;
  min-width: 24px;
  text-align: center;
  line-height: 1.4;
}

.type-stock {
  background: #F59E0B;
  color: #000;
}

.type-etf {
  background: #10b981;
  color: #fff;
}
</style>
