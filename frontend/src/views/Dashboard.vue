<template>
  <div>
    <div class="page-header dashboard-header">
      <div>
        <div class="page-title">工作台</div>
        <div class="page-subtitle">今日活动、审批与资源冲突概览</div>
      </div>
      <el-button v-if="auth.isOrganizer" type="primary" @click="$router.push('/activities/create')">
        <el-icon><Plus /></el-icon> 发布活动
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16">
      <el-col :span="6" v-for="card in cards" :key="card.label">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-body">
            <el-icon :size="40" :color="card.color"><component :is="card.icon" /></el-icon>
            <div>
              <div class="stat-value">{{ card.value }}</div>
              <div class="stat-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷入口 -->
    <el-card class="quick-card" shadow="never">
      <template #header>快捷入口</template>
      <div class="quick-btns">
        <el-button v-if="auth.isOrganizer" type="primary" @click="$router.push('/activities/create')">发布活动</el-button>
        <el-button plain @click="$router.push('/recommend')">智能推荐</el-button>
        <el-button v-if="auth.isOrganizer" plain @click="$router.push('/activities')">我的活动</el-button>
        <el-button v-if="auth.isOrganizer" plain @click="$router.push('/checkin')">签到打卡</el-button>
        <el-button plain @click="$router.push('/calendar')">查看日历</el-button>
        <el-button v-if="isAdmin" type="warning" plain @click="$router.push('/approval')">审批管理</el-button>
      </div>
    </el-card>

    <el-row :gutter="16">
      <el-col :span="14">
        <el-card shadow="never">
          <template #header>最近活动</template>
          <el-table :data="recentActivities" size="small">
            <el-table-column prop="name" label="活动名称" />
            <el-table-column prop="venue_name" label="场地" width="120" />
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag size="small">{{ statusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col v-if="isAdmin" :span="10">
        <el-card shadow="never">
          <template #header>场地使用排行</template>
          <div ref="chartRef" class="chart"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'

const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)

const stats = ref({
  ongoing_count: 0, pending_count: 0, venue_usage_rate: 0, my_integrity: 100,
  total_activities: 0, total_venues: 0, total_equipment: 0, recent_activities: [],
  my_registration_count: 0,
})
const recentActivities = ref([])
const chartRef = ref()
let chart = null

const cards = computed(() => {
  if (isAdmin.value) {
    return [
      { label: '进行中活动', value: stats.value.ongoing_count, icon: 'VideoPlay', color: '#ffa500' },
      { label: '待审批活动', value: stats.value.pending_count, icon: 'Clock', color: '#e6a23c' },
      { label: '场地时间利用率', value: stats.value.venue_usage_rate + '%', icon: 'School', color: '#67c23a' },
      { label: '我的诚信分', value: stats.value.my_integrity, icon: 'Star', color: '#f56c6c' },
    ]
  }
  return [
    { label: '我的报名', value: stats.value.my_registration_count, icon: 'Tickets', color: '#ffa500' },
    { label: '进行中活动', value: stats.value.ongoing_count, icon: 'VideoPlay', color: '#e6a23c' },
    { label: '我的诚信分', value: stats.value.my_integrity, icon: 'Star', color: '#67c23a' },
  ]
})

const statusMap = {
  DRAFT: '草稿', PENDING: '待审批', APPROVED: '已通过', REJECTED: '已驳回',
  IN_PROGRESS: '进行中', ENDED: '已结束', CANCELLED: '已取消', WITHDRAWN: '已撤回',
}
function statusText(s) { return statusMap[s] || s }

async function load() {
  const dash = await api.getDashboard()
  stats.value = dash
  recentActivities.value = dash.recent_activities
  if (isAdmin.value) {
    const venueUsage = await api.getVenueUsageStats()
    renderChart(venueUsage.slice(0, 6))
  } else {
    const regs = await api.getMyRegistrations({ page_size: 1 })
    stats.value.my_registration_count = regs.count || 0
  }
}

function renderChart(data) {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 10, right: 30, top: 20, bottom: 10, containLabel: true },
    xAxis: { type: 'value' },
    yAxis: { type: 'category', data: data.map(d => d.venue_name) },
    series: [{
      type: 'bar',
      data: data.map(d => d.activity_count),
      itemStyle: { color: '#ffa500', borderRadius: [0, 4, 4, 0] },
      label: { show: true, position: 'right' },
    }],
  })
}

onMounted(load)
onBeforeUnmount(() => { chart && chart.dispose() })
</script>

<style scoped>
.dashboard-header { margin-bottom: 18px; }
.stat-card { margin-bottom: 16px; }
.stat-body { display: flex; align-items: center; gap: 16px; }
.stat-value { font-size: 26px; font-weight: 700; }
.stat-label { font-size: 13px; color: #909399; }
.quick-card { margin-bottom: 16px; }
.quick-btns { display: flex; gap: 12px; flex-wrap: wrap; }
.chart { height: 300px; }
</style>
