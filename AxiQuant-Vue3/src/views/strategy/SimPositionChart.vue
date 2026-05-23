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

function initChart(): void {
  if (!chartRef.value) return

  chartInstance = echarts.init(chartRef.value)

  const timestamps = props.snapshots.map((s) => s.timestamp)
  const equityValues = props.snapshots.map((s) => s.equity)

  chartInstance.setOption({
    tooltip: {
      trigger: 'axis',
    },
    xAxis: {
      type: 'category',
      data: timestamps,
      axisLabel: {
        formatter: (value: string) => {
          const d = new Date(value)
          return `${d.getMonth() + 1}/${d.getDate()}`
        },
      },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (value: number) => value.toLocaleString(),
      },
    },
    series: [
      {
        type: 'line',
        data: equityValues,
        smooth: true,
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.15 },
        itemStyle: { color: '#1890ff' },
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