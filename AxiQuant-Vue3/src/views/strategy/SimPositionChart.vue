<template>
  <div ref="chartRef" style="width: 100%; height: 300px" />
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import type { Snapshot } from '@/api/simStrategy'

const props = defineProps<{
  snapshots: Snapshot[]
}>()

const chartRef = ref<HTMLDivElement | null>(null)
let chartInstance: echarts.ECharts | null = null

const DARK_THEME_OPTION = {
  backgroundColor: 'transparent',
  textStyle: { color: '#F8FAFC' },
  legend: { textStyle: { color: '#94A3B8' } },
  tooltip: {
    backgroundColor: '#272F42',
    borderColor: '#334155',
    textStyle: { color: '#F8FAFC' },
  },
  xAxis: {
    axisLine: { lineStyle: { color: '#334155' } },
    axisLabel: { color: '#94A3B8' },
    splitLine: { lineStyle: { color: '#253349' } },
  },
  yAxis: {
    axisLine: { lineStyle: { color: '#334155' } },
    axisLabel: { color: '#94A3B8' },
    splitLine: { lineStyle: { color: '#253349' } },
  },
}

function initChart(): void {
  if (!chartRef.value) return

  chartInstance = echarts.init(chartRef.value)

  const timestamps = props.snapshots.map((s) => s.timestamp)
  const equityValues = props.snapshots.map((s) => s.equity)

  chartInstance.setOption({
    ...DARK_THEME_OPTION,
    tooltip: {
      ...DARK_THEME_OPTION.tooltip,
      trigger: 'axis',
    },
    xAxis: {
      ...DARK_THEME_OPTION.xAxis,
      type: 'category',
      data: timestamps,
      axisLabel: {
        ...DARK_THEME_OPTION.xAxis.axisLabel,
        formatter: (value: string) => {
          const d = new Date(value)
          return `${d.getMonth() + 1}/${d.getDate()}`
        },
      },
    },
    yAxis: {
      ...DARK_THEME_OPTION.yAxis,
      type: 'value',
      axisLabel: {
        ...DARK_THEME_OPTION.yAxis.axisLabel,
        formatter: (value: number) => value.toLocaleString(),
      },
    },
    series: [
      {
        type: 'line',
        data: equityValues,
        smooth: true,
        lineStyle: { width: 2, color: '#F59E0B' },
        areaStyle: { opacity: 0.15, color: '#F59E0B' },
        itemStyle: { color: '#F59E0B' },
      },
    ],
    grid: {
      left: 60,
      right: 20,
      top: 20,
      bottom: 40,
    },
  })
}

function handleResize(): void {
  chartInstance?.resize()
}

onMounted(() => {
  initChart()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  chartInstance = null
})

watch(
  () => props.snapshots,
  () => {
    if (!chartInstance && chartRef.value) {
      initChart()
    } else if (chartInstance) {
      const timestamps = props.snapshots.map((s) => s.timestamp)
      const equityValues = props.snapshots.map((s) => s.equity)
      chartInstance.setOption({
        xAxis: { data: timestamps },
        series: [{ data: equityValues }],
      })
    }
  },
  { deep: true },
)
</script>