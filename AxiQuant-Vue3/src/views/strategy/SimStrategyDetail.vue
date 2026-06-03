<template>
  <a-card :title="strategy?.name ?? t('sim.title')">
    <template #extra>
      <a-space>
        <a-button
          v-if="strategy?.status !== 'running'"
          type="primary"
          @click="handleStart"
        >
          {{ t('sim.start') }}
        </a-button>
        <a-button
          v-if="strategy?.status === 'running'"
          danger
          @click="handleStop"
        >
          {{ t('sim.stop') }}
        </a-button>
        <a-button @click="router.push('/sim-strategy')">
          {{ t('common.back') }}
        </a-button>
      </a-space>
    </template>

    <a-spin :spinning="loading">
      <!-- Strategy info header -->
      <a-descriptions :column="3" bordered size="small" style="margin-bottom: 16px">
        <a-descriptions-item :label="t('sim.strategyName')">
          {{ strategy?.name }}
        </a-descriptions-item>
        <a-descriptions-item :label="t('common.status')">
          <a-badge
            :color="strategy?.status === 'running' ? 'green' : 'default'"
            :text="strategy?.status === 'running' ? t('sim.running') : t('sim.stopped')"
          />
        </a-descriptions-item>
        <a-descriptions-item :label="t('sim.strategyCode')">
          {{ strategy?.code }}
        </a-descriptions-item>
      </a-descriptions>

      <!-- Stats panel -->
      <a-row :gutter="16" style="margin-bottom: 16px">
        <a-col :span="6">
          <a-statistic
            :title="t('sim.cumulativeReturn')"
            :value="stats?.cumulative_return_pct ?? 0"
            :precision="2"
            suffix="%"
            :value-style="{ color: (stats?.cumulative_return_pct ?? 0) >= 0 ? 'var(--color-profit)' : 'var(--color-loss)' }"
          />
        </a-col>
        <a-col :span="6">
          <a-statistic
            :title="t('sim.maxDrawdown')"
            :value="stats?.max_drawdown_pct ?? 0"
            :precision="2"
            suffix="%"
            :value-style="{ color: 'var(--color-loss)' }"
          />
        </a-col>
        <a-col :span="6">
          <a-statistic
            :title="t('sim.sharpeRatio')"
            :value="stats?.sharpe_ratio ?? 0"
            :precision="2"
          />
        </a-col>
        <a-col :span="6">
          <a-statistic
            :title="t('sim.totalTrades')"
            :value="stats?.total_trades ?? 0"
          />
        </a-col>
      </a-row>

      <!-- Position chart -->
      <a-card :title="t('sim.equityCurve')" size="small" style="margin-bottom: 16px">
        <SimPositionChart :snapshots="snapshots" />
      </a-card>

      <!-- Trade list -->
      <a-card :title="t('sim.trades')" size="small">
        <a-table
          :columns="tradeColumns"
          :data-source="trades"
          :loading="tradesLoading"
          :pagination="{ pageSize: 10 }"
          row-key="id"
          size="small"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'side'">
              <a-tag :color="record.side === 'buy' ? 'green' : 'red'">
                {{ record.side === 'buy' ? '买入' : '卖出' }}
              </a-tag>
            </template>
          </template>
        </a-table>
      </a-card>
    </a-spin>
  </a-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { message } from 'ant-design-vue'
import {
  getSimStrategy,
  startSimStrategy,
  stopSimStrategy,
  listSimTrades,
  listSnapshots,
  getSimStats,
} from '@/api/simStrategy'
import type { SimStrategy, SimTrade, Snapshot, SimStats } from '@/api/simStrategy'
import SimPositionChart from './SimPositionChart.vue'

const router = useRouter()
const route = useRoute()
const { t } = useI18n()

const strategyId = route.params.id as string

const loading = ref<boolean>(false)
const tradesLoading = ref<boolean>(false)

const strategy = ref<SimStrategy | null>(null)
const trades = ref<SimTrade[]>([])
const snapshots = ref<Snapshot[]>([])
const stats = ref<SimStats | null>(null)

const tradeColumns = [
  { title: '时间', dataIndex: 'timestamp', key: 'timestamp' },
  { title: '方向', dataIndex: 'side', key: 'side' },
  { title: '标的', dataIndex: 'symbol', key: 'symbol' },
  { title: '价格', dataIndex: 'price', key: 'price' },
  { title: '数量', dataIndex: 'quantity', key: 'quantity' },
  { title: '手续费', dataIndex: 'commission', key: 'commission' },
  { title: '盈亏', dataIndex: 'pnl', key: 'pnl' },
]

async function fetchDetail(): Promise<void> {
  loading.value = true
  try {
    strategy.value = await getSimStrategy(strategyId)
  } catch {
    message.error(t('common.fail'))
  } finally {
    loading.value = false
  }
}

async function fetchTrades(): Promise<void> {
  tradesLoading.value = true
  try {
    trades.value = await listSimTrades(strategyId)
  } catch {
    // silently fail — trades are supplementary
  } finally {
    tradesLoading.value = false
  }
}

async function fetchSnapshots(): Promise<void> {
  try {
    snapshots.value = await listSnapshots(strategyId)
  } catch {
    // silently fail
  }
}

async function fetchStats(): Promise<void> {
  try {
    stats.value = await getSimStats(strategyId)
  } catch {
    // silently fail
  }
}

async function handleStart(): Promise<void> {
  try {
    await startSimStrategy(strategyId)
    message.success(t('common.success'))
    await fetchDetail()
  } catch {
    message.error(t('common.fail'))
  }
}

async function handleStop(): Promise<void> {
  try {
    await stopSimStrategy(strategyId)
    message.success(t('common.success'))
    await fetchDetail()
  } catch {
    message.error(t('common.fail'))
  }
}

onMounted(async () => {
  await fetchDetail()
  await Promise.all([fetchTrades(), fetchSnapshots(), fetchStats()])
})
</script>