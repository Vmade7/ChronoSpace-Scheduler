<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">统计报表</div>
      <div class="header-actions">
        <el-button type="success" @click="onExport('activities')"><el-icon><Download /></el-icon> 导出活动 Excel</el-button>
        <el-button type="warning" @click="onExport('conflicts')"><el-icon><Download /></el-icon> 导出冲突报告</el-button>
      </div>
    </div>

    <div class="filter-row">
      <span class="filter-label">日期范围：</span>
      <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD"
        start-placeholder="开始日期" end-placeholder="结束日期" style="width: 260px" @change="load" />
    </div>

    <!-- 治理指标 -->
    <el-row :gutter="16" class="mt">
      <el-col :span="8">
        <el-card shadow="never">
          <div class="stat"><div class="stat-value warn">{{ gov.conflict_rate }}%</div><div class="stat-label">冲突率（有冲突活动 / 提交活动）</div></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never">
          <div class="stat"><div class="stat-value">{{ gov.avg_approval_hours }}h</div><div class="stat-label">平均审批时长（待审批 → 已通过）</div></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never">
          <div class="stat"><div class="stat-value">{{ gov.with_conflict }}/{{ gov.total_submitted }}</div><div class="stat-label">有冲突 / 提交活动数</div></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>场地时间利用率（08:00-22:00）</template><div ref="venueChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>设备时间利用率</template><div ref="equipChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>热门时段分布</template><div ref="peakChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>按部门活动量</template><div ref="deptChart" class="chart"></div></el-card></el-col>
      <el-col :span="12"><el-card shadow="never" class="mt"><template #header>冲突类型分布</template><div ref="conflictChart" class="chart"></div></el-card></el-col>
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
const conflictChart = ref()
const charts = []

const dateRange = ref(null)
const gov = ref({ conflict_rate: 0, avg_approval_hours: 0, with_conflict: 0, total_submitted: 0, conflict_by_type: [] })

function init(el) {
  const c = echarts.init(el)
  charts.push(c)
  return c
}

function dateParams() {
  if (dateRange.value?.length === 2) {
    return { start_date: dateRange.value[0], end_date: dateRange.value[1] }
  }
  return {}
}

const conflictTypeMap = {
  VENUE_OVERLAP: '场地重叠', EQUIPMENT_SHORTAGE: '设备不足', CAPACITY_EXCEEDED: '超容量',
  VENUE_MAINTENANCE: '场地维护', ORGANIZER_OVERLAP: '组织者冲突',
}

async function load() {
  const p = dateParams()
  const [venue, equip, peak, dept, governance] = await Promise.all([
    api.getVenueUsageStats(p), api.getEquipmentUsageStats(p),
    api.getPeakHoursStats(p), api.getDeptSummary(p), api.getGovernanceStats(p),
  ])
  gov.value = governance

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

  const byType = governance.conflict_by_type || []
  init(conflictChart.value).setOption({
    tooltip: { trigger: 'axis' }, grid: { left: 10, right: 20, top: 10, bottom: 10, containLabel: true },
    xAxis: { type: 'category', data: byType.map(c => conflictTypeMap[c.conflict_type] || c.conflict_type || '未知') },
    yAxis: { type: 'value', minInterval: 1 },
    series: [{ type: 'bar', data: byType.map(c => c.count), itemStyle: { color: '#f56c6c' }, label: { show: true, position: 'top' } }],
  })
}

function download(res, filename) {
  const url = URL.createObjectURL(res.data)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

async function onExport(kind) {
  if (kind === 'activities') {
    download(await api.exportActivities(), 'activities.xlsx')
  } else {
    download(await api.exportConflicts(), 'conflicts.xlsx')
  }
  ElMessage.success('已导出')
}

onMounted(load)
onBeforeUnmount(() => charts.forEach(c => c.dispose()))
</script>

<style scoped>
.chart { height: 300px; }
.mt { margin-top: 16px; }
.header-actions { display: flex; gap: 8px; }
.filter-row { display: flex; align-items: center; margin-bottom: 4px; }
.filter-label { font-size: 13px; color: #606266; }
.stat { text-align: center; padding: 8px 0; }
.stat-value { font-size: 28px; font-weight: 700; color: #303133; }
.stat-value.warn { color: #e6a23c; }
.stat-label { margin-top: 6px; font-size: 12px; color: #909399; }
</style>
