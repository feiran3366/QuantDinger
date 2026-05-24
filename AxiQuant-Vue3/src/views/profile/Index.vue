<template>
  <div class="profile-page">
    <a-tabs v-model:activeKey="activeTab" type="card">
      <a-tab-pane key="info" :tab="$t('profile.profileInfo')">
        <ProfileInfo />
      </a-tab-pane>
      <a-tab-pane key="password" :tab="$t('profile.changePassword')">
        <PasswordChange />
      </a-tab-pane>
      <a-tab-pane key="credits" :tab="$t('profile.creditsLog')">
        <CreditsLog />
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import ProfileInfo from './ProfileInfo.vue'
import PasswordChange from './PasswordChange.vue'
import CreditsLog from './CreditsLog.vue'

const activeTab = ref<string>('info')
</script>

<style scoped>
.profile-page {
  height: 100%;
  padding: 16px;
}
</style>