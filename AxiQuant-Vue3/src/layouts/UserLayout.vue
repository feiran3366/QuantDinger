<template>
  <div class="user-layout">
    <div class="content">
      <div class="top">
        <div class="header">
          <h1 class="title">Axi Quant</h1>
        </div>
        <div class="desc">
          AI 驱动的量化交易研究平台
        </div>
      </div>
      <router-view />
    </div>
  </div>
</template>

<style scoped>
.user-layout {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  align-items: center;
  justify-content: center;
  background: #f0f2f5;
}

.content {
  width: 400px;
}

.top {
  text-align: center;
  margin-bottom: 40px;
}

.header {
  height: 44px;
  line-height: 44px;
}

.title {
  font-size: 33px;
  color: rgba(0, 0, 0, 0.85);
  font-family: Avenir, 'Helvetica Neue', Arial, Helvetica, sans-serif;
  font-weight: 600;
  position: relative;
  top: 2px;
}

.desc {
  font-size: 14px;
  color: rgba(0, 0, 0, 0.45);
  margin-top: 12px;
}
</style>