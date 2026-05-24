<template>
  <div class="billing-page">
    <!-- Current billing status -->
    <a-card :title="t('billing.currentStatus')" style="margin-bottom: 16px">
      <a-row :gutter="16">
        <a-col :span="8">
          <a-statistic :title="t('billing.creditsBalance')" :value="billingInfo?.credits_balance ?? 0" />
        </a-col>
        <a-col :span="8">
          <a-statistic :title="t('billing.vipStatus')">
            <template #formatter>
              <a-badge v-if="billingInfo?.vip_is_lifetime" :text="t('billing.lifetimeVip')" color="gold" />
              <a-badge v-else-if="billingInfo?.is_vip" :text="billingInfo?.vip_plan ?? t('billing.vip')" color="green" />
              <span v-else>{{ t('billing.notVip') }}</span>
            </template>
          </a-statistic>
        </a-col>
        <a-col :span="8">
          <a-statistic :title="t('billing.vipExpires')">
            <template #formatter>
              <span v-if="billingInfo?.vip_is_lifetime">{{ t('billing.lifetimeVip') }}</span>
              <span v-else-if="billingInfo?.vip_expires_at">{{ billingInfo?.vip_expires_at }}</span>
              <span v-else>--</span>
            </template>
          </a-statistic>
        </a-col>
      </a-row>
    </a-card>

    <!-- Admin activation notice -->
    <a-alert :message="t('billing.adminActivationNotice')" type="info" show-icon style="margin-bottom: 16px" />

    <!-- Plans grid -->
    <a-card :title="t('billing.availablePlans')">
      <a-row :gutter="16">
        <a-col v-for="plan in plans" :key="plan.plan_key" :span="8">
          <a-card hoverable style="margin-bottom: 16px">
            <template #title>{{ plan.name }}</template>
            <template #extra>
              <span style="font-size: 20px; font-weight: 600">${{ plan.price_usd }}</span>
            </template>
            <a-statistic :title="t('billing.creditsGrant')" :value="plan.credits_grant" />
            <p v-if="plan.description" style="margin-top: 8px">{{ plan.description }}</p>
            <div v-if="plan.features?.length" style="margin-top: 8px">
              <p v-for="f in plan.features" :key="f" style="margin: 4px 0">{{ f }}</p>
            </div>
          </a-card>
        </a-col>
      </a-row>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { message } from 'ant-design-vue'
import { getBillingPlans } from '@/api/billing'
import type { BillingPlan, BillingInfo } from '@/api/billing'

const { t } = useI18n()

const plans = ref<BillingPlan[]>([])
const billingInfo = ref<BillingInfo | null>(null)
const loading = ref<boolean>(false)

async function fetchBillingData(): Promise<void> {
  loading.value = true
  try {
    const result = await getBillingPlans()
    plans.value = result.data.plans
    billingInfo.value = result.data.billing
  } catch {
    message.error(t('common.fail'))
  } finally {
    loading.value = false
  }
}

onMounted(fetchBillingData)
</script>

<style scoped>
.billing-page {
  height: 100%;
  padding: 16px;
}
</style>