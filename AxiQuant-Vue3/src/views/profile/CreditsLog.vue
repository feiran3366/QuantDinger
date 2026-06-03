<template>
  <a-card :title="$t('profile.creditsLog')">
    <a-table
      :columns="columns"
      :data-source="logData"
      :loading="loading"
      :pagination="pagination"
      :row-key="(record: CreditsLogItem) => record.id"
      @change="handleTableChange"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'amount'">
          <span :class="record.amount > 0 ? 'amount-positive' : 'amount-negative'">
            {{ record.amount > 0 ? '+' : '' }}{{ record.amount }}
          </span>
        </template>
        <template v-if="column.dataIndex === 'created_at'">
          {{ formatDate(record.created_at) }}
        </template>
      </template>
    </a-table>
  </a-card>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { getCreditsLog } from '@/api/profile'
import type { CreditsLogItem } from '@/api/profile'

const { t } = useI18n()

const loading = ref<boolean>(false)
const logData = ref<CreditsLogItem[]>([])
const total = ref<number>(0)
const currentPage = ref<number>(1)
const pageSize = ref<number>(20)

const pagination = computed(() => ({
  current: currentPage.value,
  pageSize: pageSize.value,
  total: total.value,
  showSizeChanger: false,
  showTotal: (tot: number) => `${t('common.total')} ${tot}`,
}))

const columns = computed(() => [
  { title: t('profile.action'), dataIndex: 'action', key: 'action' },
  { title: t('profile.amount'), dataIndex: 'amount', key: 'amount' },
  { title: t('profile.balanceAfter'), dataIndex: 'balance_after', key: 'balance_after' },
  { title: t('profile.feature'), dataIndex: 'feature', key: 'feature' },
  { title: t('profile.remark'), dataIndex: 'remark', key: 'remark' },
  { title: t('common.time'), dataIndex: 'created_at', key: 'created_at' },
])

function formatDate(dateStr: string): string {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString()
}

function handleTableChange(pag: { current: number; pageSize: number }): void {
  currentPage.value = pag.current
  pageSize.value = pag.pageSize
  loadLog()
}

async function loadLog(): Promise<void> {
  loading.value = true
  try {
    const result = await getCreditsLog(currentPage.value, pageSize.value)
    logData.value = result.items ?? []
    total.value = result.total ?? 0
  } catch {
    logData.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadLog()
})
</script>

<style scoped>
.amount-positive {
  color: var(--color-profit);
  font-weight: 600;
}

.amount-negative {
  color: var(--color-loss);
  font-weight: 600;
}
</style>