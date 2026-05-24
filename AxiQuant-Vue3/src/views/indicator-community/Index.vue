<template>
  <div class="indicator-community-page">
    <a-tabs v-model:activeKey="activeTab" type="card">
      <a-tab-pane key="browse" :tab="t('indicatorCommunity.browse')">
        <div class="filter-bar">
          <a-input
            v-model:value="keyword"
            :placeholder="t('indicatorCommunity.searchPlaceholder')"
            allow-clear
            style="width: 240px"
            @change="handleSearch"
          >
            <template #prefix><SearchOutlined /></template>
          </a-input>

          <a-select
            v-model:value="pricingType"
            :placeholder="t('indicatorCommunity.pricingType')"
            style="width: 120px"
            @change="handleSearch"
          >
            <a-select-option value="">{{ t('indicatorCommunity.allPricing') }}</a-select-option>
            <a-select-option value="free">{{ t('indicatorCommunity.freePricing') }}</a-select-option>
            <a-select-option value="paid">{{ t('indicatorCommunity.paidPricing') }}</a-select-option>
          </a-select>

          <a-select
            v-model:value="sortBy"
            :placeholder="t('indicatorCommunity.sortBy')"
            style="width: 140px"
            @change="handleSearch"
          >
            <a-select-option value="score">{{ t('indicatorCommunity.scoreSort') }}</a-select-option>
            <a-select-option value="newest">{{ t('indicatorCommunity.newestSort') }}</a-select-option>
            <a-select-option value="hot">{{ t('indicatorCommunity.hotSort') }}</a-select-option>
            <a-select-option value="price_asc">{{ t('indicatorCommunity.priceAscSort') }}</a-select-option>
            <a-select-option value="price_desc">{{ t('indicatorCommunity.priceDescSort') }}</a-select-option>
            <a-select-option value="rating">{{ t('indicatorCommunity.ratingSort') }}</a-select-option>
          </a-select>
        </div>

        <a-spin :spinning="loading">
          <a-row :gutter="16" v-if="indicators.length > 0">
            <a-col :span="6" v-for="item in indicators" :key="item.id">
              <IndicatorCard :indicator="item" style="margin-bottom: 16px" />
            </a-col>
          </a-row>
          <a-empty v-else :description="t('indicatorCommunity.noResults')" />
        </a-spin>

        <div class="pagination-wrap" v-if="total > 0">
          <a-pagination
            v-model:current="page"
            :total="total"
            :page-size="pageSize"
            show-quick-jumper
            @change="handlePageChange"
          />
        </div>
      </a-tab-pane>

      <a-tab-pane key="purchases" :tab="t('indicatorCommunity.myPurchases')">
        <a-table
          :columns="purchaseColumns"
          :data-source="purchases"
          :loading="purchasesLoading"
          row-key="id"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'indicator_name'">
              <a @click="router.push(`/indicator-community/${record.indicator_id}`)">
                {{ record.indicator_name }}
              </a>
            </template>
            <template v-if="column.dataIndex === 'price'">
              {{ record.price === 0 ? t('indicatorCommunity.freePricing') : record.price }}
            </template>
            <template v-if="column.dataIndex === 'purchased_at'">
              {{ formatDate(record.purchased_at) }}
            </template>
          </template>
          <template #emptyText>
            <a-empty :description="t('indicatorCommunity.noPurchases')" />
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { SearchOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import { getMarketIndicators, getMyPurchases } from '@/api/community'
import type { MarketIndicator, PurchaseItem } from '@/api/community'
import IndicatorCard from './IndicatorCard.vue'

const router = useRouter()
const { t } = useI18n()

const activeTab = ref<string>('browse')
const keyword = ref<string>('')
const pricingType = ref<string>('')
const sortBy = ref<string>('score')
const page = ref<number>(1)
const pageSize = ref<number>(12)
const total = ref<number>(0)

const loading = ref<boolean>(false)
const indicators = ref<MarketIndicator[]>([])

const purchasesLoading = ref<boolean>(false)
const purchases = ref<PurchaseItem[]>([])

const purchaseColumns = [
  { title: t('indicatorCommunity.indicatorName'), dataIndex: 'indicator_name', key: 'indicator_name' },
  { title: t('indicatorCommunity.price'), dataIndex: 'price', key: 'price' },
  { title: t('common.time'), dataIndex: 'purchased_at', key: 'purchased_at' },
]

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString()
}

async function fetchIndicators(): Promise<void> {
  loading.value = true
  try {
    const res = await getMarketIndicators({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      pricing_type: pricingType.value || undefined,
      sort_by: sortBy.value,
    })
    const data = res as unknown as { items: MarketIndicator[]; total: number }
    indicators.value = data.items
    total.value = data.total
  } catch {
    message.error(t('common.fail'))
  } finally {
    loading.value = false
  }
}

async function fetchPurchases(): Promise<void> {
  purchasesLoading.value = true
  try {
    const res = await getMyPurchases()
    purchases.value = res as unknown as PurchaseItem[]
  } catch {
    message.error(t('common.fail'))
  } finally {
    purchasesLoading.value = false
  }
}

function handleSearch(): void {
  page.value = 1
  fetchIndicators()
}

function handlePageChange(newPage: number): void {
  page.value = newPage
  fetchIndicators()
}

onMounted(() => {
  fetchIndicators()
  fetchPurchases()
})
</script>

<style scoped>
.indicator-community-page {
  padding: 16px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>