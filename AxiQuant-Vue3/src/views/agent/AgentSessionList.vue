<template>
  <div class="session-list">
    <div class="session-list-header">
      <span class="session-list-title">{{ t('agent.sessionList') }}</span>
      <a-button type="primary" size="small" @click="handleNewSession">
        <template #icon><PlusOutlined /></template>
        {{ t('agent.newSession') }}
      </a-button>
    </div>
    <div class="session-list-body">
      <a-empty
        v-if="sessions.length === 0"
        :description="t('agent.noSession')"
        :image-style="{ height: '40px' }"
      />
      <div v-else class="session-items">
        <div
          v-for="session in sessions"
          :key="session.id"
          :class="[
            'session-item',
            { 'session-item--active': session.id === currentSessionId },
          ]"
          @click="emit('switch', session.id)"
        >
          <div class="session-item-info">
            <div class="session-item-title">{{ session.title || t('agent.newSession') }}</div>
            <div class="session-item-time">{{ formatTime(session.updated_at || session.created_at) }}</div>
          </div>
          <a-button
            type="text"
            size="small"
            class="session-delete-btn"
            @click.stop="handleDelete(session.id)"
          >
            <template #icon><DeleteOutlined /></template>
          </a-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons-vue'
import type { AgentSession } from '@/composables/useAgentChat'

const { t } = useI18n()

const props = defineProps<{
  sessions: AgentSession[]
  currentSessionId: string
}>()

const emit = defineEmits<{
  new: []
  switch: [id: string]
  remove: [id: string]
}>()

function handleNewSession(): void {
  emit('new')
}

function handleDelete(id: string): void {
  emit('remove', id)
}

function formatTime(dateStr: string): string {
  if (!dateStr) return ''
  try {
    const date = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)

    if (diffMins < 1) return '刚刚'
    if (diffMins < 60) return `${diffMins}分钟前`
    if (diffHours < 24) return `${diffHours}小时前`
    if (diffDays < 7) return `${diffDays}天前`

    return date.toLocaleDateString('zh-CN', {
      month: 'numeric',
      day: 'numeric',
    })
  } catch {
    return dateStr
  }
}
</script>

<style scoped>
.session-list {
  height: 100%;
  max-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-muted);
  border-right: 1px solid var(--color-border);
  overflow: hidden;
}

.session-list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid var(--color-border);
}

.session-list-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--color-foreground);
}

.session-list-body {
  flex: 1;
  overflow-y: auto;
}

.session-items {
  padding: 8px;
}

.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background var(--transition-duration) var(--transition-easing);
  margin-bottom: 4px;
}

.session-item:hover {
  background: var(--color-hover);
}

.session-item--active {
  background: var(--color-active);
  border: 1px solid var(--color-active-border);
}

.session-item-info {
  flex: 1;
  min-width: 0;
}

.session-item-title {
  font-size: 14px;
  color: var(--color-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-item-time {
  font-size: 12px;
  color: var(--color-muted-foreground);
  margin-top: 2px;
}

.session-delete-btn {
  opacity: 0;
  transition: opacity var(--transition-duration) var(--transition-easing);
  color: var(--color-muted-foreground);
}

.session-item:hover .session-delete-btn {
  opacity: 1;
}

.session-delete-btn:hover {
  color: var(--color-destructive);
}
</style>