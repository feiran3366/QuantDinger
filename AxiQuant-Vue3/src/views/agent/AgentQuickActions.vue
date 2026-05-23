<template>
  <div class="quick-actions">
    <div class="quick-actions-grid">
      <div
        v-for="action in actions"
        :key="action.key"
        class="quick-action-card"
        @click="emit('send', action.prompt)"
      >
        <component :is="action.icon" class="quick-action-icon" />
        <div class="quick-action-label">{{ t(action.labelKey) }}</div>
        <div class="quick-action-desc">{{ t(action.descKey) }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import {
  SearchOutlined,
  StockOutlined,
  BarChartOutlined,
  FileTextOutlined,
  CodeOutlined,
  HistoryOutlined,
} from '@ant-design/icons-vue'

const { t } = useI18n()

const emit = defineEmits<{
  send: [prompt: string]
}>()

const actions = [
  {
    key: 'industry-research',
    icon: SearchOutlined,
    labelKey: 'agent.quickActions.industryResearch',
    descKey: 'agent.quickActions.industryResearchDesc',
    prompt: '请帮我分析一下当前热门行业的投资机会和风险',
  },
  {
    key: 'stock-filter',
    icon: StockOutlined,
    labelKey: 'agent.quickActions.stockFilter',
    descKey: 'agent.quickActions.stockFilterDesc',
    prompt: '帮我筛选符合条件的股票，给出筛选逻辑和结果',
  },
  {
    key: 'stock-analysis',
    icon: BarChartOutlined,
    labelKey: 'agent.quickActions.stockAnalysis',
    descKey: 'agent.quickActions.stockAnalysisDesc',
    prompt: '请帮我分析某只股票的技术面和基本面',
  },
  {
    key: 'financial-report',
    icon: FileTextOutlined,
    labelKey: 'agent.quickActions.financialReport',
    descKey: 'agent.quickActions.financialReportDesc',
    prompt: '帮我解读最新财报数据，分析营收和利润趋势',
  },
  {
    key: 'indicator-generate',
    icon: CodeOutlined,
    labelKey: 'agent.quickActions.indicatorGenerate',
    descKey: 'agent.quickActions.indicatorGenerateDesc',
    prompt: '帮我生成一个量化交易指标代码',
  },
  {
    key: 'trade-review',
    icon: HistoryOutlined,
    labelKey: 'agent.quickActions.tradeReview',
    descKey: 'agent.quickActions.tradeReviewDesc',
    prompt: '帮我复盘最近的交易记录，分析得失原因',
  },
]
</script>

<style scoped>
.quick-actions {
  display: flex;
  justify-content: center;
  padding: 40px 20px;
}

.quick-actions-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  max-width: 600px;
  width: 100%;
}

.quick-action-card {
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 12px;
  padding: 20px 16px;
  cursor: pointer;
  transition: all 0.2s ease;
  text-align: center;
}

.quick-action-card:hover {
  border-color: #1890ff;
  box-shadow: 0 2px 8px rgba(24, 144, 255, 0.15);
  transform: translateY(-2px);
}

.quick-action-icon {
  font-size: 24px;
  color: #1890ff;
  margin-bottom: 8px;
}

.quick-action-label {
  font-size: 14px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 4px;
}

.quick-action-desc {
  font-size: 12px;
  color: #8c8c8c;
  line-height: 1.4;
}
</style>