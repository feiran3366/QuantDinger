<template>
  <a-modal
    :open="open"
    :title="t('indicatorIde.saveAsModalTitle')"
    :ok-text="t('indicatorIde.saveAsConfirm')"
    :cancel-text="t('common.cancel')"
    @ok="handleConfirm"
    @cancel="emit('close')"
  >
    <div class="save-as-form">
      <div class="form-item">
        <label class="form-label">{{ t('indicatorIde.saveAsNameLabel') }}</label>
        <a-input
          v-model:value="name"
          :placeholder="t('indicatorIde.saveAsNamePlaceholder')"
          @press-enter="handleConfirm"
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
  defaultName: string
}>()

const emit = defineEmits<{
  close: []
  confirm: [name: string]
}>()

const { t } = useI18n()

const name = ref('')

watch(() => props.open, (val) => {
  if (val) {
    name.value = props.defaultName + t('indicatorIde.nameCopySuffix')
  }
})

function handleConfirm(): void {
  const trimmed = name.value.trim()
  if (!trimmed) return
  emit('confirm', trimmed)
}
</script>

<style scoped>
.save-as-form {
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
</style>
