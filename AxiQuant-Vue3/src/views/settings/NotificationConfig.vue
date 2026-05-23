<template>
  <a-card :title="$t('settings.notificationConfig')" :loading="loadingConfig">
    <a-form
      :model="formState"
      layout="vertical"
      @finish="handleSave"
    >
      <a-form-item :label="$t('settings.wechatWebhook')" name="wechat_webhook">
        <a-input
          v-model:value="formState.wechat_webhook"
          :placeholder="$t('settings.webhookPlaceholder')"
        />
      </a-form-item>

      <a-form-item :label="$t('settings.feishuWebhook')" name="feishu_webhook">
        <a-input
          v-model:value="formState.feishu_webhook"
          :placeholder="$t('settings.webhookPlaceholder')"
        />
      </a-form-item>

      <a-form-item :label="$t('settings.dingdingWebhook')" name="dingding_webhook">
        <a-input
          v-model:value="formState.dingding_webhook"
          :placeholder="$t('settings.webhookPlaceholder')"
        />
      </a-form-item>

      <a-form-item>
        <a-button
          type="primary"
          html-type="submit"
          :loading="saving"
        >
          {{ saving ? $t('settings.saving') : $t('settings.saveConfig') }}
        </a-button>
      </a-form-item>
    </a-form>
  </a-card>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import {
  getNotificationConfig,
  saveNotificationConfig,
} from '@/api/settings'
import type { NotificationConfig } from '@/api/settings'

const { t } = useI18n()

const loadingConfig = ref<boolean>(false)
const saving = ref<boolean>(false)

const formState = reactive<NotificationConfig>({
  wechat_webhook: '',
  feishu_webhook: '',
  dingding_webhook: '',
})

async function loadConfig(): Promise<void> {
  loadingConfig.value = true
  try {
    const config = await getNotificationConfig()
    formState.wechat_webhook = config.wechat_webhook ?? ''
    formState.feishu_webhook = config.feishu_webhook ?? ''
    formState.dingding_webhook = config.dingding_webhook ?? ''
  } catch {
    message.error(t('settings.loadNotificationFail'))
  } finally {
    loadingConfig.value = false
  }
}

async function handleSave(): Promise<void> {
  saving.value = true
  try {
    await saveNotificationConfig({ ...formState })
    message.success(t('settings.notificationSaved'))
  } catch {
    message.error(t('settings.notificationSaveFail'))
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadConfig()
})
</script>

<style scoped>
</style>