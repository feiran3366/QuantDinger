<template>
  <a-modal
    :open="open"
    :title="t('indicatorIde.publishModalTitle')"
    :ok-text="t('common.confirm')"
    :cancel-text="t('common.cancel')"
    @ok="handleConfirm"
    @cancel="emit('close')"
  >
    <div class="publish-form">
      <div class="form-item">
        <label class="form-label">{{ t('indicatorIde.publishPricingType') }}</label>
        <a-radio-group v-model:value="pricingType">
          <a-radio value="free">{{ t('indicatorIde.publishFree') }}</a-radio>
          <a-radio value="paid">{{ t('indicatorIde.publishPaid') }}</a-radio>
        </a-radio-group>
      </div>

      <div v-if="pricingType === 'paid'" class="form-item">
        <label class="form-label">{{ t('indicatorIde.publishPrice') }}</label>
        <a-input-number
          v-model:value="price"
          :min="1"
          :placeholder="t('indicatorIde.publishPrice')"
          class="price-input"
        />
      </div>

      <div class="form-item">
        <a-checkbox v-model:checked="vipFree">
          {{ t('indicatorIde.publishVipFree') }}
        </a-checkbox>
      </div>

      <div class="form-item">
        <label class="form-label">{{ t('indicatorIde.publishDescription') }}</label>
        <a-textarea
          v-model:value="description"
          :rows="4"
          :placeholder="t('indicatorIde.publishDescription')"
        />
      </div>
    </div>
  </a-modal>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  open: boolean
  indicatorName: string
}>()

const emit = defineEmits<{
  close: []
  confirm: [payload: { pricingType: string; price: number; vipFree: boolean; description: string }]
}>()

const { t } = useI18n()

const pricingType = ref('free')
const price = ref(1)
const vipFree = ref(false)
const description = ref('')

watch(() => props.open, (val) => {
  if (val) {
    pricingType.value = 'free'
    price.value = 1
    vipFree.value = false
    description.value = ''
  }
})

function handleConfirm(): void {
  emit('confirm', {
    pricingType: pricingType.value,
    price: pricingType.value === 'paid' ? price.value : 0,
    vipFree: vipFree.value,
    description: description.value,
  })
}
</script>

<style scoped>
.publish-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-label {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
}

.price-input {
  width: 160px;
}
</style>
