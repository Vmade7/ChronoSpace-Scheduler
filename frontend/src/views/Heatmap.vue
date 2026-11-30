<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">冲突热力图</div>
      <el-date-picker v-model="date" type="date" value-format="YYYY-MM-DD" @change="load" />
    </div>
    <div ref="chartRef" class="heatmap"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import * as api from '../api'

const chartRef = ref()
const date = ref('')
let chart = null

async function load() {
  // 拉取该日所有已通过/进行中的活动，构建 场地 x 时段 的占用矩阵
  const data = await api.getActivities({ page_size: 100, status: 'APPROVED' })
  let activities = data.results || data
  if (date.value) activities = activities.filter(a => a.date === date.value)

  const venues = [...new Set(activities.map(a => a.venue_name).filter(Boolean))]
  const hours = Array.from({ length: 15 }, (_, i) => i + 8) // 8:00 - 22:00

  const matrix = []
  venues.forEach((v, vi) => {
    hours.forEach((h, hi) => {
      const count = activities.filter(a => a.venue_name === v && Number(a.start_time.slice(0, 2)) <= h && Number(a.end_time.slice(0, 2)) > h).length
      matrix.push([hi, vi, count || 0])
    })
  })

  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { position: 'top', formatter: p => `${venues[p.value[1]]} ${hours[p.value[0]]}:00 活动数: ${p.value[2]}` },
    grid: { left: 120, right: 20, top: 20, bottom: 60 },
    xAxis: { type: 'category', data: hours.map(h => h + ':00'), splitArea: { show: true } },
    yAxis: { type: 'category', data: venues, splitArea: { show: true } },
    visualMap: { min: 0, max: 2, calculable: true, orient: 'horizontal', left: 'center', bottom: 0, inRange: { color: ['#f0f9eb', '#ffa500', '#f56c6c'] } },
    series: [{ type: 'heatmap', data: matrix, label: { show: false }, emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' } } }],
  })
}

onMounted(load)
onBeforeUnmount(() => chart && chart.dispose())
</script>

<style scoped>
.heatmap { height: 500px; }
</style>
