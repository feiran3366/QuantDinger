<template>
  <a-card :title="$t('profile.profileInfo')" :loading="loading">
    <template #extra>
      <a-button v-if="!editing" type="link" @click="startEdit">
        {{ $t('profile.editProfile') }}
      </a-button>
      <a-space v-else>
        <a-button type="primary" :loading="saving" @click="handleSave">
          {{ $t('profile.saveProfile') }}
        </a-button>
        <a-button @click="cancelEdit">
          {{ $t('common.cancel') }}
        </a-button>
      </a-space>
    </template>

    <!-- Display mode -->
    <template v-if="!editing">
      <a-descriptions bordered :column="1" size="middle">
        <a-descriptions-item :label="$t('profile.nickname')">
          {{ profile?.nickname || profile?.username || '-' }}
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.avatar')">
          {{ profile?.avatar || '-' }}
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.email')">
          {{ profile?.email || '-' }}
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.role')">
          {{ profile?.role || '-' }}
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.timezone')">
          {{ profile?.timezone || '-' }}
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.credits')">
          <a-statistic :value="profile?.credits ?? 0" :precision="0" />
        </a-descriptions-item>
        <a-descriptions-item :label="$t('profile.vipStatus')">
          <a-badge
            v-if="profile?.vip_is_lifetime"
            status="processing"
            :text="$t('profile.vipLifetime')"
          />
          <a-badge
            v-else-if="isVipActive"
            status="success"
            :text="$t('profile.vipExpires') + ': ' + formatDate(profile?.vip_expires_at)"
          />
          <span v-else>{{ $t('profile.notVip') }}</span>
        </a-descriptions-item>
      </a-descriptions>
    </template>

    <!-- Edit mode -->
    <a-form v-else :model="editForm" layout="vertical" @finish="handleSave">
      <a-form-item :label="$t('profile.nickname')" name="nickname">
        <a-input v-model:value="editForm.nickname" />
      </a-form-item>
      <a-form-item :label="$t('profile.avatar')" name="avatar">
        <a-input v-model:value="editForm.avatar" />
      </a-form-item>
      <a-form-item :label="$t('profile.timezone')" name="timezone">
        <a-select v-model:value="editForm.timezone" show-search>
          <a-select-option v-for="tz in timezones" :key="tz" :value="tz">
            {{ tz }}
          </a-select-option>
        </a-select>
      </a-form-item>
    </a-form>
  </a-card>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import { getProfile, updateProfile } from '@/api/profile'
import type { UserProfile } from '@/api/profile'

const { t } = useI18n()

const loading = ref<boolean>(false)
const saving = ref<boolean>(false)
const editing = ref<boolean>(false)
const profile = ref<UserProfile | null>(null)

const editForm = reactive<{ nickname: string; avatar: string; timezone: string }>({
  nickname: '',
  avatar: '',
  timezone: '',
})

const TIMEZONES = [
  'Asia/Shanghai',
  'Asia/Hong_Kong',
  'Asia/Tokyo',
  'Asia/Singapore',
  'Asia/Kolkata',
  'Europe/London',
  'Europe/Berlin',
  'Europe/Moscow',
  'America/New_York',
  'America/Chicago',
  'America/Denver',
  'America/Los_Angeles',
  'America/Sao_Paulo',
  'Australia/Sydney',
  'Pacific/Auckland',
  'UTC',
]

const timezones = computed<string[]>(() => TIMEZONES)

const isVipActive = computed<boolean>(() => {
  if (!profile.value?.vip_expires_at) return false
  return new Date(profile.value.vip_expires_at) > new Date()
})

function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString()
}

function startEdit(): void {
  if (!profile.value) return
  editForm.nickname = profile.value.nickname ?? ''
  editForm.avatar = profile.value.avatar ?? ''
  editForm.timezone = profile.value.timezone ?? 'UTC'
  editing.value = true
}

function cancelEdit(): void {
  editing.value = false
}

async function loadProfile(): Promise<void> {
  loading.value = true
  try {
    profile.value = await getProfile()
  } catch {
    message.error(t('profile.profileUpdateFail'))
  } finally {
    loading.value = false
  }
}

async function handleSave(): Promise<void> {
  saving.value = true
  try {
    await updateProfile({
      nickname: editForm.nickname,
      avatar: editForm.avatar,
      timezone: editForm.timezone,
    })
    message.success(t('profile.profileUpdated'))
    editing.value = false
    await loadProfile()
  } catch {
    message.error(t('profile.profileUpdateFail'))
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadProfile()
})
</script>

<style scoped>
</style>