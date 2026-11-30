<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="6" v-for="card in cards" :key="card.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <template #header>我的活动类型分布</template>
      <div ref="chartRef" class="chart"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import * as api from '../api'

const stats = ref({ activity_count: 0, approved_count: 0, ended_count: 0, total_credit_hours: 0, attendance_rate: 100 })
const chartRef = ref()
let chart = null

const cards = computed(() => [
  { label: '我的活动数', value: stats.value.activity_count },
  { label: '已通过', value: stats.value.approved_count },
  { label: '已结束', value: stats.value.ended_count },
  { label: '出勤率', value: stats.value.attendance_rate + '%' },
])

async function load() {
  const [summary, activities] = await Promise.all([
    api.getMyStats(),
    api.getActivities({ page_size: 100 }),
  ])
  stats.value = summary
  const rows = activities.results || activities
  const typeCount = {}
  rows.forEach(a => { typeCount[a.type] = (typeCount[a.type] || 0) + 1 })
  const typeNames = { LECTURE: '讲座', CLUB: '社团', SPORTS: '体育', ART: '文艺', MEETING: '会议', OTHER: '其他' }

  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie', radius: '60%',
      data: Object.entries(typeCount).map(([k, v]) => ({ name: typeNames[k] || k, value: v })),
    }],
  })
}

onMounted(load)
onBeforeUnmount(() => chart && chart.dispose())
</script>

<style scoped>
.stat-card { margin-bottom: 16px; text-align: center; }
.stat-value { font-size: 28px; font-weight: 700; color: #ffa500; }
.stat-label { font-size: 13px; color: #909399; }
.chart { height: 350px; }
</style>
