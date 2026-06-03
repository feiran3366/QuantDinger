<template>
  <a-layout style="min-height: 100vh; height: 100vh">
    <a-layout-sider
      v-model:collapsed="collapsed"
      theme="dark"
      collapsible
      :width="220"
    >
      <div class="logo">
        <h1 v-if="!collapsed">Axi Quant</h1>
        <h1 v-else>AQ</h1>
      </div>
      <a-menu
        v-model:selectedKeys="selectedKeys"
        theme="dark"
        mode="inline"
      >
        <a-menu-item key="/agent" @click="navigate('/agent')">
          <template #icon><MessageOutlined /></template>
          <span>{{ $t('menu.agent') }}</span>
        </a-menu-item>
        <a-menu-item key="/sim-strategy" @click="navigate('/sim-strategy')">
          <template #icon><LineChartOutlined /></template>
          <span>{{ $t('menu.simStrategy') }}</span>
        </a-menu-item>
        <a-menu-item key="/indicator-community" @click="navigate('/indicator-community')">
          <template #icon><AppstoreOutlined /></template>
          <span>{{ $t('menu.indicatorCommunity') }}</span>
        </a-menu-item>
        <a-menu-item key="/indicator-ide" @click="navigate('/indicator-ide')">
          <template #icon><CodeOutlined /></template>
          <span>{{ $t('menu.indicatorIde') }}</span>
        </a-menu-item>
        <a-menu-item key="/settings" @click="navigate('/settings')">
          <template #icon><SettingOutlined /></template>
          <span>{{ $t('menu.settings') }}</span>
        </a-menu-item>
        <a-menu-item key="/billing" @click="navigate('/billing')">
          <template #icon><CreditCardOutlined /></template>
          <span>{{ $t('menu.billing') }}</span>
        </a-menu-item>
        <a-menu-item key="/profile" @click="navigate('/profile')">
          <template #icon><UserOutlined /></template>
          <span>{{ $t('menu.profile') }}</span>
        </a-menu-item>
      </a-menu>
    </a-layout-sider>
    <a-layout style="height: 100%">
      <a-layout-header class="app-header">
        <span class="header-title">{{ currentTitle }}</span>
        <a-button type="text" @click="handleLogout">
          <template #icon><LogoutOutlined /></template>
          {{ $t('menu.logout') }}
        </a-button>
      </a-layout-header>
      <a-layout-content class="app-content">
        <router-view />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  MessageOutlined,
  LineChartOutlined,
  AppstoreOutlined,
  CodeOutlined,
  SettingOutlined,
  CreditCardOutlined,
  UserOutlined,
  LogoutOutlined,
} from '@ant-design/icons-vue'
import { useUserStore } from '@/store/user'
import { useI18n } from 'vue-i18n'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const { t } = useI18n()

const collapsed = ref<boolean>(false)
const selectedKeys = ref<string[]>([route.path])

const currentTitle = computed(() => {
  if (route.meta?.title) {
    const titleKey = route.meta.title as string
    return t(titleKey) !== titleKey ? t(titleKey) : titleKey
  }
  return 'Axi Quant'
})

watch(
  () => route.path,
  (path) => {
    selectedKeys.value = [path]
  },
)

function navigate(path: string): void {
  router.push(path)
}

function handleLogout(): void {
  userStore.clearToken()
  router.push({ name: 'Login' })
}
</script>

<style scoped>
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.logo h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  white-space: nowrap;
}

.app-header {
  background: var(--glass-bg);
  backdrop-filter: blur(var(--glass-blur));
  -webkit-backdrop-filter: blur(var(--glass-blur));
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--color-border);
}

.header-title {
  font-size: 16px;
  font-weight: 500;
  color: var(--color-foreground);
}

.app-content {
  margin: 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
</style>