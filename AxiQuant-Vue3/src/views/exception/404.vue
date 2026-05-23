<template>
  <a-result
    status="404"
    title="404"
    sub-title="页面未找到"
  >
    <template #extra>
      <a-button type="primary" @click="goHome">返回首页</a-button>
    </template>
  </a-result>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

function goHome(): void {
  router.push({ name: 'AgentChat' })
}
</script>