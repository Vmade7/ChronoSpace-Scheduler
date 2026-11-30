<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">统计报表</div>
      <el-button type="success" @click="onExport"><el-icon><Download /></el-icon> 导出 Excel</el-button>
    </div>

    <el-row :gutter="16">
      <el-col :span="12"><el-card shadow="never"><template #header>场地时间利用率（08:00-22:00）</template><div ref="venueChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never"><template #header>设备时间利用率</template><div ref="equipChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>热门时段分布</template><div ref="peakChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>按部门活动量</template><div ref="deptChart" class="chart"></div></el-card></el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import * as api from '../api'

const venueChart = ref()
const equipChart = ref()
const peakChart = ref()
const deptChart = ref()
const charts = []

function init(el) {
  const c = echarts.init(el)
  charts.push(c)
  return c
}

async function load() {
  const [venue, equip, peak, dept] = await Promise.all([
    api.getVenueUsageStats(), api.getEquipmentUsageStats(),
    api.getPeakHoursStats(), api.getDeptSummary(),
  ])

  init(venueChart.value).setOption({
    tooltip: { trigger: 'axis', formatter: p => `${p[0].name}<br/>时间利用率：${p[0].value}%` },
    grid: { left: 10, right: 40, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' } },
    yAxis: { type: 'category', data: venue.map(v => v.venue_name) },
    series: [{ type: 'bar', data: venue.map(v => v.utilization_rate ?? v.rate ?? 0), itemStyle: { color: '#ffa500' }, label: { show: true, position: 'right', formatter: '{c}%' } }],
  })

  init(equipChart.value).setOption({
    tooltip: { trigger: 'axis' }, grid: { left: 10, right: 30, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'category', data: equip.map(e => e.equipment_name) },
    yAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' } },
    series: [{ type: 'bar', data: equip.map(e => e.time_utilization_rate ?? e.rate ?? 0), itemStyle: { color: '#67c23a' }, label: { show: true, formatter: '{c}%' } }],
  })

  init(peakChart.value).setOption({
    tooltip: {}, grid: { left: 10, right: 20, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'category', data: peak.map(p => p.hour + ':00') },
    yAxis: { type: 'value' },
    series: [{ type: 'line', data: peak.map(p => p.count), smooth: true, areaStyle: { opacity: 0.2 }, itemStyle: { color: '#409eff' } }],
  })

  init(deptChart.value).setOption({
    tooltip: { trigger: 'item' },
    series: [{ type: 'pie', radius: ['40%', '70%'], data: dept.map(d => ({ name: d.department, value: d.count })) }],
  })
}

async function onExport() {
  const res = await api.exportActivities()
  const url = URL.createObjectURL(res.data)
  const a = document.createElement('a')
  a.href = url
  a.download = 'activities.xlsx'
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('已导出')
}

onMounted(load)
onBeforeUnmount(() => charts.forEach(c => c.dispose()))
</script>

<style scoped>
.chart { height: 300px; }
.mt { margin-top: 16px; }
</style>
