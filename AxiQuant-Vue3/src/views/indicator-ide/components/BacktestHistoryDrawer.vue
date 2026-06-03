<template>
  <a-drawer
    :open="open"
    :title="t('indicatorIde.history')"
    :width="900"
    @close="emit('close')"
    class="backtest-history-drawer"
  >
    <div class="drawer-toolbar">
      <a-button type="primary" size="small" :loading="loading" @click="loadRuns">
        <template #icon><ReloadOutlined /></template>
        {{ t('common.refresh') }}
      </a-button>
    </div>

    <a-table
      :columns="columns"
      :data-source="runs"
      :loading="loading"
      size="small"
      :pagination="{ pageSize: 15, size: 'small' }"
      row-key="id"
      @row-click="handleRowClick"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'totalReturn'">
          <span :class="record.totalReturn >= 0 ? 'profit' : 'loss'">
            {{ (record.totalReturn * 100).toFixed(2) }}%
          </span>
        </template>
        <template v-if="column.key === 'maxDrawdown'">
          <span class="loss">{{ (record.maxDrawdown * 100).toFixed(2) }}%</span>
        </template>
      </template>
    </a-table>
  </a-drawer>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { getBacktestHistory, type BacktestHistoryRun } from '@/api/indicator'

const { t } = useI18n()

const props = defineProps<{
  open: boolean
  indicatorId: number | null
}>()

const emit = defineEmits<{
  close: []
  select: [runId: string]
}>()

const runs = ref<BacktestHistoryRun[]>([])
const loading = ref(false)

const columns = computed(() => [
  { title: t('indicatorIde.toolbar.watchlist'), dataIndex: 'symbol', key: 'symbol', width: 100 },
  { title: t('indicatorIde.toolbar.timeframe'), dataIndex: 'timeframe', key: 'timeframe', width: 60 },
  { title: t('indicatorIde.start'), dataIndex: 'startDate', key: 'startDate', width: 100 },
  { title: t('indicatorIde.end'), dataIndex: 'endDate', key: 'endDate', width: 100 },
  { title: t('indicatorIde.totalReturn'), key: 'totalReturn', width: 100 },
  { title: t('indicatorIde.maxDrawdown'), key: 'maxDrawdown', width: 100 },
  { title: t('indicatorIde.tradeCount'), dataIndex: 'tradeCount', key: 'tradeCount', width: 60 },
  { title: t('indicatorIde.history'), dataIndex: 'createdAt', key: 'createdAt', width: 140 },
])

async function loadRuns() {
  if (!props.indicatorId) return
  loading.value = true
  try {
    runs.value = await getBacktestHistory(props.indicatorId)
  } catch { /* silent */ } finally {
    loading.value = false
  }
}

function handleRowClick(record: BacktestHistoryRun) {
  emit('select', record.id)
}

watch(() => props.open, (val) => {
  if (val && props.indicatorId) loadRuns()
})
</script>

<style scoped>
.drawer-toolbar {
  margin-bottom: 12px;
}
.profit {
  color: var(--color-profit);
  font-weight: 600;
}
.loss {
  color: var(--color-loss);
  font-weight: 600;
}
</style>
