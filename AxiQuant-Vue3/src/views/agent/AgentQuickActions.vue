<template>
  <div class="quick-actions">
    <div class="quick-actions-grid">
      <div
        v-for="action in actions"
        :key="action.key"
        class="quick-action-card"
        @click="emit('fill', action.prompt)"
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
  fill: [prompt: string]
}>()

const actions = [
  {
    key: 'industry-research',
    icon: SearchOutlined,
    labelKey: 'agent.quickActions.industryResearch',
    descKey: 'agent.quickActions.industryResearchDesc',
    prompt: '请帮我分析一下[行业名称]的投资机会和风险',
  },
  {
    key: 'stock-filter',
    icon: StockOutlined,
    labelKey: 'agent.quickActions.stockFilter',
    descKey: 'agent.quickActions.stockFilterDesc',
    prompt: '帮我筛选符合条件的股票，筛选条件：',
  },
  {
    key: 'stock-analysis',
    icon: BarChartOutlined,
    labelKey: 'agent.quickActions.stockAnalysis',
    descKey: 'agent.quickActions.stockAnalysisDesc',
    prompt: '请帮我分析[股票名称/代码]的技术面和基本面',
  },
  {
    key: 'financial-report',
    icon: FileTextOutlined,
    labelKey: 'agent.quickActions.financialReport',
    descKey: 'agent.quickActions.financialReportDesc',
    prompt: '帮我解读[公司名称]最新财报数据，分析营收和利润趋势',
  },
  {
    key: 'indicator-generate',
    icon: CodeOutlined,
    labelKey: 'agent.quickActions.indicatorGenerate',
    descKey: 'agent.quickActions.indicatorGenerateDesc',
    prompt: '帮我生成一个量化交易指标代码，指标逻辑：',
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
  background: var(--color-card);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  padding: 20px 16px;
  cursor: pointer;
  transition: all var(--transition-duration) var(--transition-easing);
  text-align: center;
}

.quick-action-card:hover {
  border-color: var(--color-primary);
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.15);
  transform: translateY(-2px);
}

.quick-action-icon {
  font-size: 24px;
  color: var(--color-primary);
  margin-bottom: 8px;
}

.quick-action-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--color-foreground);
  margin-bottom: 4px;
}

.quick-action-desc {
  font-size: 12px;
  color: var(--color-muted-foreground);
  line-height: 1.4;
}
</style>