<template>
  <a-card :title="$t('settings.llmConfig')" :loading="loadingConfig">
    <a-form
      :model="formState"
      layout="vertical"
      @finish="handleSave"
    >
      <a-form-item :label="$t('settings.provider')" name="provider">
        <a-select
          v-model:value="formState.provider"
          :placeholder="$t('settings.providerPlaceholder')"
          @change="handleProviderChange"
        >
          <a-select-option value="openai">OpenAI</a-select-option>
          <a-select-option value="deepseek">DeepSeek</a-select-option>
          <a-select-option value="qwen">Qwen (DashScope)</a-select-option>
          <a-select-option value="ollama">Ollama</a-select-option>
        </a-select>
      </a-form-item>

      <a-form-item :label="$t('settings.apiKey')" name="api_key">
        <a-input-password
          v-if="!showApiKey"
          v-model:value="formState.api_key"
          :placeholder="$t('settings.apiKeyPlaceholder')"
        >
          <template #suffix>
            <a-button size="small" type="link" @click="showApiKey = true">
              {{ $t('settings.showApiKey') }}
            </a-button>
          </template>
        </a-input-password>
        <a-input
          v-else
          v-model:value="formState.api_key"
          :placeholder="$t('settings.apiKeyPlaceholder')"
        >
          <template #suffix>
            <a-button size="small" type="link" @click="showApiKey = false">
              {{ $t('settings.hideApiKey') }}
            </a-button>
          </template>
        </a-input>
      </a-form-item>

      <a-form-item :label="$t('settings.baseUrl')" name="base_url">
        <a-input
          v-model:value="formState.base_url"
          :placeholder="$t('settings.baseUrlPlaceholder')"
        />
        <div class="field-hint">{{ $t('settings.baseUrlOptional') }} — {{ defaultBaseUrl }}</div>
      </a-form-item>

      <a-form-item :label="$t('settings.model')" name="model">
        <a-select
          v-model:value="formState.model"
          :placeholder="$t('settings.modelPlaceholder')"
        >
          <a-select-option
            v-for="m in availableModels"
            :key="m"
            :value="m"
          >
            {{ m }}
          </a-select-option>
        </a-select>
      </a-form-item>

      <a-form-item>
        <a-space>
          <a-button
            type="primary"
            html-type="submit"
            :loading="saving"
          >
            {{ saving ? $t('settings.saving') : $t('settings.saveConfig') }}
          </a-button>
          <a-button
            :loading="testing"
            @click="handleTestConnection"
          >
            {{ testing ? $t('settings.testing') : $t('settings.testConnection') }}
          </a-button>
        </a-space>
      </a-form-item>
    </a-form>

    <a-alert
      v-if="testResult"
      :type="testResult.success ? 'success' : 'error'"
      :message="testResult.success ? $t('settings.connectionSuccess') : $t('settings.connectionFail')"
      :description="testResult.message"
      show-icon
      closable
      class="test-result-alert"
    />
  </a-card>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import {
  getLLMConfig,
  saveLLMConfig,
  testLLMConnection,
} from '@/api/settings'
import type { LLMConfig, TestConnectionResult } from '@/api/settings'

const { t } = useI18n()

const loadingConfig = ref<boolean>(false)
const saving = ref<boolean>(false)
const testing = ref<boolean>(false)
const showApiKey = ref<boolean>(false)
const testResult = ref<TestConnectionResult | null>(null)

const formState = reactive<LLMConfig>({
  provider: '',
  model: '',
  api_key: '',
  base_url: '',
  temperature: 0.7,
  max_tokens: 4096,
})

const DEFAULT_BASE_URLS: Record<string, string> = {
  openai: 'https://api.openai.com/v1',
  deepseek: 'https://api.deepseek.com/v1',
  qwen: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
  ollama: 'http://localhost:11434',
}

const PROVIDER_MODELS: Record<string, string[]> = {
  openai: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo', 'o1', 'o1-mini', 'o3-mini'],
  deepseek: ['deepseek-chat', 'deepseek-reasoner'],
  qwen: ['qwen-max', 'qwen-plus', 'qwen-turbo', 'qwen-long'],
  ollama: ['llama3', 'qwen2', 'mistral', 'codellama', 'deepseek-coder'],
}

const defaultBaseUrl = computed<string>(() => DEFAULT_BASE_URLS[formState.provider] ?? '')

const availableModels = computed<string[]>(() => PROVIDER_MODELS[formState.provider] ?? [])

function maskApiKey(key: string): string {
  if (!key || key.length <= 4) return key
  return `sk-...${key.slice(-4)}`
}

function handleProviderChange(provider: string): void {
  formState.model = ''
  formState.base_url = DEFAULT_BASE_URLS[provider] ?? ''
  // Ollama doesn't need an API key
  if (provider === 'ollama') {
    formState.api_key = ''
  }
}

async function loadConfig(): Promise<void> {
  loadingConfig.value = true
  try {
    const config = await getLLMConfig()
    formState.provider = config.provider ?? ''
    formState.model = config.model ?? ''
    formState.api_key = config.api_key ?? ''
    formState.base_url = config.base_url ?? ''
    formState.temperature = config.temperature ?? 0.7
    formState.max_tokens = config.max_tokens ?? 4096
  } catch {
    message.error(t('settings.loadConfigFail'))
  } finally {
    loadingConfig.value = false
  }
}

async function handleSave(): Promise<void> {
  saving.value = true
  try {
    await saveLLMConfig({ ...formState })
    message.success(t('settings.configSaved'))
  } catch {
    message.error(t('settings.configSaveFail'))
  } finally {
    saving.value = false
  }
}

async function handleTestConnection(): Promise<void> {
  if (!formState.provider || !formState.model) {
    message.warning(t('settings.provider') + ' / ' + t('settings.model'))
    return
  }
  testing.value = true
  testResult.value = null
  try {
    const payload: LLMConfig = {
      ...formState,
      base_url: formState.base_url || DEFAULT_BASE_URLS[formState.provider] || '',
    }
    testResult.value = await testLLMConnection(payload)
  } catch (err: unknown) {
    const errorMessage = err instanceof Error ? err.message : String(err)
    testResult.value = {
      success: false,
      message: t('settings.connectionError') + ': ' + errorMessage,
    }
  } finally {
    testing.value = false
  }
}

onMounted(() => {
  loadConfig()
})
</script>

<style scoped>
.field-hint {
  font-size: 12px;
  color: rgba(0, 0, 0, 0.45);
  margin-top: 4px;
}

.test-result-alert {
  margin-top: 16px;
}
</style>