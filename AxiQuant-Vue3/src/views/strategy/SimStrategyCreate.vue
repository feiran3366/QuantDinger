<template>
  <a-card :title="t('sim.createStrategy')">
    <a-form
      :model="formState"
      :rules="rules"
      :label-col="{ span: 6 }"
      :wrapper-col="{ span: 14 }"
      @finish="handleSubmit"
    >
      <a-form-item :label="t('sim.strategyName')" name="name">
        <a-input v-model:value="formState.name" />
      </a-form-item>

      <a-form-item :label="t('sim.strategyCode')" name="code">
        <a-textarea v-model:value="formState.code" :rows="6" />
      </a-form-item>

      <a-form-item name="symbol" :label="t('sim.symbol')">
        <a-select v-model:value="formState.symbol">
          <a-select-option value="a_share">A 股</a-select-option>
          <a-select-option value="hk">港股</a-select-option>
          <a-select-option value="us">美股</a-select-option>
        </a-select>
      </a-form-item>

      <a-form-item name="timeframe" :label="t('sim.timeframe')">
        <a-select v-model:value="formState.timeframe">
          <a-select-option value="1min">1min</a-select-option>
          <a-select-option value="5min">5min</a-select-option>
          <a-select-option value="15min">15min</a-select-option>
          <a-select-option value="1h">1h</a-select-option>
          <a-select-option value="1d">1d</a-select-option>
        </a-select>
      </a-form-item>

      <a-form-item name="initial_capital" :label="t('sim.initialCapital')">
        <a-input-number
          v-model:value="formState.initial_capital"
          :min="1000"
          :step="10000"
          :formatter="(v: number) => `${v}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')"
          :parser="(v: string) => v.replace(/,/g, '')"
        />
      </a-form-item>

      <a-form-item :wrapper-col="{ offset: 6, span: 14 }">
        <a-space>
          <a-button type="primary" html-type="submit" :loading="submitting">
            {{ t('common.create') }}
          </a-button>
          <a-button @click="router.push('/sim-strategy')">
            {{ t('common.cancel') }}
          </a-button>
        </a-space>
      </a-form-item>
    </a-form>
  </a-card>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { message } from 'ant-design-vue'
import type { Rule } from 'ant-design-vue/es/form'
import { createSimStrategy } from '@/api/simStrategy'
import type { CreateSimStrategyParams } from '@/api/simStrategy'

const router = useRouter()
const { t } = useI18n()

const submitting = ref<boolean>(false)

const formState = reactive<CreateSimStrategyParams>({
  name: '',
  code: '',
  symbol: 'a_share',
  timeframe: '1d',
  initial_capital: 100000,
})

const rules: Record<string, Rule[]> = {
  name: [{ required: true, message: t('sim.strategyName') + ' required' }],
  code: [{ required: true, message: t('sim.strategyCode') + ' required' }],
}

async function handleSubmit(): Promise<void> {
  submitting.value = true
  try {
    const strategy = await createSimStrategy({ ...formState })
    message.success(t('common.success'))
    router.push(`/sim-strategy/${strategy.id}`)
  } catch {
    message.error(t('common.fail'))
  } finally {
    submitting.value = false
  }
}
</script>