<template>
  <div class="backtest-params">
    <div class="params-header">
      <span class="params-title">{{ t('backtest.params') }}</span>
      <a-space>
        <a-tooltip :title="t('backtest.history')">
          <a-button size="small" @click="$emit('showHistory')">
            <template #icon><HistoryOutlined /></template>
          </a-button>
        </a-tooltip>
        <a-button
          type="primary"
          size="small"
          :loading="running"
          :disabled="!canRun"
          @click="$emit('run')"
        >
          {{ running ? t('backtest.running') : t('backtest.run') }}
        </a-button>
      </a-space>
    </div>

    <div class="params-body">
      <!-- Date range -->
      <div class="param-section">
        <div class="section-label">{{ t('backtest.dateRange') }}</div>
        <div class="preset-buttons">
          <a-button
            v-for="preset in datePresets"
            :key="preset.key"
            size="small"
            :type="isPresetActive(preset.key) ? 'primary' : 'default'"
            @click="applyPreset(preset.key)"
          >
            {{ preset.label }}
          </a-button>
        </div>
        <a-row :gutter="8">
          <a-col :span="12">
            <a-date-picker
              :value="startDateDayjs"
              :placeholder="t('backtest.startDate')"
              style="width: 100%"
              size="small"
              @change="(_d: unknown, ds: string) => $emit('update:startDate', ds)"
            />
          </a-col>
          <a-col :span="12">
            <a-date-picker
              :value="endDateDayjs"
              :placeholder="t('backtest.endDate')"
              style="width: 100%"
              size="small"
              @change="(_d: unknown, ds: string) => $emit('update:endDate', ds)"
            />
          </a-col>
        </a-row>
      </div>

      <!-- Capital & Leverage -->
      <div class="param-section">
        <div class="section-label">{{ t('backtest.capital') }}</div>
        <a-row :gutter="8">
          <a-col :span="14">
            <a-input-number
              :value="initialCapital"
              :min="10000"
              :step="10000"
              size="small"
              style="width: 100%"
              :addon-before="'¥'"
              @change="(v: number) => $emit('update:initialCapital', v)"
            />
          </a-col>
          <a-col :span="10">
            <a-input-number
              :value="leverage"
              :min="1"
              :max="4"
              :step="1"
              size="small"
              style="width: 100%"
              :addon-after="'x'"
              @change="(v: number) => $emit('update:leverage', v)"
            />
          </a-col>
        </a-row>
      </div>

      <!-- Fees -->
      <div class="param-section">
        <div class="section-label">{{ t('backtest.fees') }}</div>
        <a-row :gutter="8">
          <a-col :span="12">
            <a-tooltip :title="t('backtest.commissionTip')">
              <a-input-number
                :value="commission * 100"
                :min="0"
                :max="1"
                :step="0.01"
                :precision="3"
                size="small"
                style="width: 100%"
                :addon-after="'%'"
                @change="(v: number) => $emit('update:commission', v / 100)"
              />
            </a-tooltip>
          </a-col>
          <a-col :span="12">
            <a-tooltip :title="t('backtest.slippageTip')">
              <a-input-number
                :value="slippage * 100"
                :min="0"
                :max="1"
                :step="0.01"
                :precision="3"
                size="small"
                style="width: 100%"
                :addon-after="'%'"
                @change="(v: number) => $emit('update:slippage', v / 100)"
              />
            </a-tooltip>
          </a-col>
        </a-row>
      </div>

      <!-- Direction & MTF -->
      <div class="param-section">
        <div class="section-label">{{ t('backtest.direction') }}</div>
        <a-radio-group
          :value="tradeDirection"
          size="small"
          button-style="solid"
          @change="handleDirectionChange"
        >
          <a-radio-button value="long">{{ t('backtest.long') }}</a-radio-button>
          <a-radio-button value="short">{{ t('backtest.short') }}</a-radio-button>
          <a-radio-button value="both">{{ t('backtest.both') }}</a-radio-button>
        </a-radio-group>
        <a-checkbox
          :checked="enableMtf"
          style="margin-left: 12px"
          @change="handleMtfChange"
        >
          {{ t('backtest.mtf') }}
        </a-checkbox>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { HistoryOutlined } from '@ant-design/icons-vue'
import dayjs from 'dayjs'

const { t } = useI18n()

const props = defineProps<{
  startDate: string
  endDate: string
  initialCapital: number
  leverage: number
  commission: number
  slippage: number
  tradeDirection: 'long' | 'short' | 'both'
  enableMtf: boolean
  running: boolean
  canRun: boolean
  selectedIndicatorId: number | null
}>()

const emit = defineEmits<{
  'update:startDate': [value: string]
  'update:endDate': [value: string]
  'update:initialCapital': [value: number]
  'update:leverage': [value: number]
  'update:commission': [value: number]
  'update:slippage': [value: number]
  'update:tradeDirection': [value: 'long' | 'short' | 'both']
  'update:enableMtf': [value: boolean]
  run: []
  showHistory: []
}>()

const startDateDayjs = computed(() =>
  props.startDate ? dayjs(props.startDate) : null
)
const endDateDayjs = computed(() =>
  props.endDate ? dayjs(props.endDate) : null
)

interface DatePreset {
  key: string
  label: string
  months: number | null
}

const datePresets: DatePreset[] = [
  { key: '1M', label: '1M', months: 1 },
  { key: '3M', label: '3M', months: 3 },
  { key: '6M', label: '6M', months: 6 },
  { key: '1Y', label: '1Y', months: 12 },
  { key: '2Y', label: '2Y', months: 24 },
  { key: '3Y', label: '3Y', months: 36 },
  { key: 'YTD', label: 'YTD', months: null },
]

const activePreset = computed<string | null>(() => {
  const end = dayjs(props.endDate)
  const start = dayjs(props.startDate)
  if (!end.isValid() || !start.isValid()) return null

  for (const preset of datePresets) {
    if (preset.key === 'YTD') {
      const ytdStart = dayjs().startOf('year')
      if (start.isSame(ytdStart, 'day') && end.isSame(dayjs(), 'day')) return 'YTD'
    } else if (preset.months) {
      const expectedStart = end.subtract(preset.months, 'month')
      if (start.isSame(expectedStart, 'day')) return preset.key
    }
  }
  return null
})

function isPresetActive(key: string): boolean {
  return activePreset.value === key
}

function applyPreset(key: string): void {
  const today = dayjs().format('YYYY-MM-DD')
  let start: string

  if (key === 'YTD') {
    start = dayjs().startOf('year').format('YYYY-MM-DD')
  } else {
    const preset = datePresets.find((p) => p.key === key)
    const months = preset?.months ?? 3
    start = dayjs().subtract(months, 'month').format('YYYY-MM-DD')
  }

  emit('update:startDate', start)
  emit('update:endDate', today)
}

function handleDirectionChange(e: unknown): void {
  const val = (e as { target: { value: string } }).target.value as 'long' | 'short' | 'both'
  emit('update:tradeDirection', val)
}

function handleMtfChange(e: unknown): void {
  const checked = (e as { target: { checked: boolean } }).target.checked
  emit('update:enableMtf', checked)
}
</script>

<style scoped>
.backtest-params {
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 8px;
  overflow: hidden;
}

.params-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border-bottom: 1px solid var(--color-border);
  background: var(--color-muted);
}

.params-title {
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-foreground);
}

.params-body {
  padding: 12px 14px;
}

.param-section {
  margin-bottom: 14px;
}

.param-section:last-child {
  margin-bottom: 0;
}

.section-label {
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  margin-bottom: 6px;
  font-weight: 500;
}

.preset-buttons {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}
</style>
