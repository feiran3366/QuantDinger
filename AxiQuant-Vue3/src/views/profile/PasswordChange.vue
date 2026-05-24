<template>
  <a-card :title="$t('profile.changePassword')">
    <a-form
      :model="formState"
      layout="vertical"
      @finish="handleChangePassword"
    >
      <a-form-item
        :label="$t('profile.oldPassword')"
        name="old_password"
        :rules="[{ required: true, message: $t('profile.oldPassword') + ' is required' }]"
      >
        <a-input-password v-model:value="formState.old_password" />
      </a-form-item>

      <a-form-item
        :label="$t('profile.newPassword')"
        name="new_password"
        :rules="[{ required: true, min: 6, message: $t('profile.passwordMinLength') }]"
      >
        <a-input-password v-model:value="formState.new_password" />
      </a-form-item>

      <a-form-item
        :label="$t('profile.confirmPassword')"
        name="confirm_password"
        :rules="confirmPasswordRules"
      >
        <a-input-password v-model:value="formState.confirm_password" />
      </a-form-item>

      <a-form-item>
        <a-button type="primary" html-type="submit" :loading="submitting">
          {{ $t('profile.changePassword') }}
        </a-button>
      </a-form-item>
    </a-form>
  </a-card>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import { changePassword } from '@/api/profile'

const { t } = useI18n()

const submitting = ref<boolean>(false)

const formState = reactive<{
  old_password: string
  new_password: string
  confirm_password: string
}>({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

const confirmPasswordRules = [
  { required: true, message: t('profile.confirmPassword') + ' is required' },
  {
    validator: (_rule: unknown, value: string) => {
      if (value && value !== formState.new_password) {
        return Promise.reject(t('profile.passwordMismatch'))
      }
      return Promise.resolve()
    },
  },
]

async function handleChangePassword(): Promise<void> {
  submitting.value = true
  try {
    await changePassword({
      old_password: formState.old_password,
      new_password: formState.new_password,
    })
    message.success(t('profile.passwordChanged'))
    formState.old_password = ''
    formState.new_password = ''
    formState.confirm_password = ''
  } catch {
    message.error(t('profile.passwordChangeFail'))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
</style>