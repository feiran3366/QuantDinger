<template>
  <div class="settings-page">
    <a-tabs v-model:activeKey="activeTab" type="card">
      <a-tab-pane key="llm" :tab="$t('settings.llmConfig')">
        <LLMConfig />
      </a-tab-pane>
      <a-tab-pane key="notification" :tab="$t('settings.notificationConfig')">
        <NotificationConfig />
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import LLMConfig from './LLMConfig.vue'
import NotificationConfig from './NotificationConfig.vue'

const activeTab = ref<string>('llm')
</script>

<style scoped>
.settings-page {
  height: 100%;
  padding: 16px;
}
</style>