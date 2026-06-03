<template>
  <a-card hoverable class="indicator-card" @click="handleClick">
    <template #title>
      <span class="indicator-title">{{ displayName }}</span>
    </template>

    <template #extra>
      <a-tag v-if="indicator.pricing_type === 'free'" color="green">
        {{ t('indicatorCommunity.freePricing') }}
      </a-tag>
      <a-tag v-else-if="indicator.pricing_type === 'paid' && indicator.vip_free" color="gold">
        {{ t('indicatorCommunity.vipFree') }}
      </a-tag>
      <a-tag v-else-if="indicator.pricing_type === 'paid'" color="orange">
        {{ indicator.price }} {{ t('indicatorCommunity.paidPricing') }}
      </a-tag>
    </template>

    <p class="indicator-desc">{{ displayDesc }}</p>

    <div class="indicator-stats">
      <a-rate :value="indicator.avg_rating" disabled allow-half :count="5" class="indicator-rating" />
      <span class="rating-count">({{ indicator.rating_count }})</span>
      <span class="purchase-count">
        {{ indicator.purchase_count }} {{ t('indicatorCommunity.purchaseCount') }}
      </span>
    </div>
  </a-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import type { MarketIndicator } from '@/api/community'

const props = defineProps<{
  indicator: MarketIndicator
}>()

const router = useRouter()
const { t, locale } = useI18n()

const displayName = computed<string>(() => {
  if (props.indicator.name_i18n && props.indicator.name_i18n[locale.value]) {
    return props.indicator.name_i18n[locale.value]
  }
  return props.indicator.name
})

const displayDesc = computed<string>(() => {
  const raw = props.indicator.description_i18n && props.indicator.description_i18n[locale.value]
    ? props.indicator.description_i18n[locale.value]
    : props.indicator.description
  if (raw.length > 80) {
    return raw.slice(0, 80) + '...'
  }
  return raw
})

function handleClick(): void {
  router.push(`/indicator-community/${props.indicator.id}`)
}
</script>

<style scoped>
.indicator-card {
  cursor: pointer;
  transition: transform var(--transition-duration) var(--transition-easing);
}

.indicator-card:hover {
  transform: translateY(-2px);
}

.indicator-title {
  font-weight: 600;
}

.indicator-desc {
  color: var(--color-muted-foreground);
  margin-bottom: 8px;
  line-height: 1.4;
}

.indicator-stats {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--color-muted-foreground);
}

.indicator-rating {
  font-size: 13px;
}

.rating-count {
  color: var(--color-muted-foreground);
  margin-right: 12px;
}

.purchase-count {
  color: var(--color-muted-foreground);
}
</style>