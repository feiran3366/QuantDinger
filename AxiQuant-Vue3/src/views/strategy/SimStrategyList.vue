<template>
  <a-card :title="t('sim.title')">
    <template #extra>
      <a-button type="primary" @click="router.push('/sim-strategy/create')">
        <template #icon><PlusOutlined /></template>
        {{ t('sim.createStrategy') }}
      </a-button>
    </template>

    <a-table
      :columns="columns"
      :data-source="strategies"
      :loading="loading"
      :pagination="{ pageSize: 10 }"
      row-key="id"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'name'">
          <a @click="router.push(`/sim-strategy/${record.id}`)">{{ record.name }}</a>
        </template>

        <template v-if="column.dataIndex === 'status'">
          <a-badge
            :color="record.status === 'running' ? 'green' : 'default'"
            :text="record.status === 'running' ? t('sim.running') : t('sim.stopped')"
          />
        </template>

        <template v-if="column.dataIndex === 'action'">
          <a-space>
            <a-button
              v-if="record.status !== 'running'"
              type="link"
              size="small"
              @click="handleStart(record.id)"
            >
              {{ t('sim.start') }}
            </a-button>
            <a-button
              v-if="record.status === 'running'"
              type="link"
              size="small"
              danger
              @click="handleStop(record.id)"
            >
              {{ t('sim.stop') }}
            </a-button>
            <a-popconfirm
              :title="t('common.confirm')"
              @confirm="handleDelete(record.id)"
            >
              <a-button type="link" size="small" danger>
                {{ t('common.delete') }}
              </a-button>
            </a-popconfirm>
          </a-space>
        </template>
      </template>
    </a-table>
  </a-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { PlusOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import {
  listSimStrategies,
  deleteSimStrategy,
  startSimStrategy,
  stopSimStrategy,
} from '@/api/simStrategy'
import type { SimStrategy } from '@/api/simStrategy'

const router = useRouter()
const { t } = useI18n()

const strategies = ref<SimStrategy[]>([])
const loading = ref<boolean>(false)

const columns = [
  { title: t('sim.strategyName'), dataIndex: 'name', key: 'name' },
  { title: t('common.status'), dataIndex: 'status', key: 'status' },
  { title: t('common.action'), dataIndex: 'action', key: 'action', width: 200 },
]

async function fetchStrategies(): Promise<void> {
  loading.value = true
  try {
    strategies.value = await listSimStrategies()
  } catch {
    message.error(t('common.fail'))
  } finally {
    loading.value = false
  }
}

async function handleStart(id: string): Promise<void> {
  try {
    await startSimStrategy(id)
    message.success(t('common.success'))
    await fetchStrategies()
  } catch {
    message.error(t('common.fail'))
  }
}

async function handleStop(id: string): Promise<void> {
  try {
    await stopSimStrategy(id)
    message.success(t('common.success'))
    await fetchStrategies()
  } catch {
    message.error(t('common.fail'))
  }
}

async function handleDelete(id: string): Promise<void> {
  try {
    await deleteSimStrategy(id)
    message.success(t('common.success'))
    await fetchStrategies()
  } catch {
    message.error(t('common.fail'))
  }
}

onMounted(fetchStrategies)
</script>