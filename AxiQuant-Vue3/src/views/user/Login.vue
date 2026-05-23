<template>
  <div class="login-page">
    <a-card class="login-card">
      <a-form
        :model="formState"
        @finish="handleLogin"
        layout="vertical"
      >
        <a-form-item
          name="username"
          :rules="[{ required: true, message: t('login.usernameRequired') }]"
        >
          <a-input
            v-model:value="formState.username"
            :placeholder="t('login.username')"
            size="large"
          >
            <template #prefix><UserOutlined /></template>
          </a-input>
        </a-form-item>
        <a-form-item
          name="password"
          :rules="[{ required: true, message: t('login.passwordRequired') }]"
        >
          <a-input-password
            v-model:value="formState.password"
            :placeholder="t('login.password')"
            size="large"
          >
            <template #prefix><LockOutlined /></template>
          </a-input-password>
        </a-form-item>
        <a-form-item>
          <a-button
            type="primary"
            html-type="submit"
            size="large"
            :loading="loading"
            block
          >
            {{ t('login.submit') }}
          </a-button>
        </a-form-item>
      </a-form>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { UserOutlined, LockOutlined } from '@ant-design/icons-vue'
import { login, getInfo } from '@/api/auth'
import { useUserStore } from '@/store/user'
import { message } from 'ant-design-vue'

const { t } = useI18n()
const router = useRouter()
const userStore = useUserStore()

const formState = reactive({
  username: '',
  password: '',
})

const loading = ref<boolean>(false)

async function handleLogin(): Promise<void> {
  loading.value = true
  try {
    const result = await login(formState)
    userStore.setToken(result.token)
    const info = await getInfo()
    userStore.userInfo.id = info.id
    userStore.userInfo.username = info.username
    userStore.userInfo.email = info.email
    userStore.userInfo.role = info.role
    userStore.userInfo.avatar = info.avatar
    userStore.permissions = info.permissions
    message.success(t('login.success'))
    router.push({ name: 'AgentChat' })
  } catch (error: unknown) {
    const err = error as Error
    message.error(err.message || t('login.failed'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  display: flex;
  justify-content: center;
  align-items: center;
}

.login-card {
  width: 100%;
  border-radius: 8px;
}
</style>