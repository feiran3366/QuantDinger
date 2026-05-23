<template>
  <div class="agent-page">
    <a-card :title="$t('agent.title')">
      <a-empty :description="$t('agent.noSession')" />
    </a-card>
  </div>
</template>

<style scoped>
.agent-page {
  height: 100%;
}
</style>