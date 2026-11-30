<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <div class="page-title">我的报名</div>
        <div class="page-subtitle">已报名的活动、取消报名与签到入口</div>
      </div>
    </div>

    <el-empty v-if="!loading && rows.length === 0" description="还没有报名任何活动" />
    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="activity_name" label="活动" min-width="180" />
      <el-table-column prop="venue_name" label="场地" width="150" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column label="时间" width="150">
        <template #default="{ row }">{{ row.start_time }} - {{ row.end_time }}</template>
      </el-table-column>
      <el-table-column label="报名状态" width="100">
        <template #default="{ row }">
          <el-tag size="small" type="success">{{ row.status === 'REGISTERED' ? '已报名' : '已取消' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/activities/${row.activity}`)">详情</el-button>
          <el-button size="small" type="primary" @click="onCheckIn(row)">签到</el-button>
          <el-button size="small" type="warning" plain @click="onCancel(row)">取消报名</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await api.getMyRegistrations({ page: page.value, page_size: pageSize.value })
    rows.value = data.results || data
    total.value = data.count || rows.value.length
  } finally {
    loading.value = false
  }
}

async function onCheckIn(row) {
  await api.checkin({ activity_id: row.activity, status: 'on-time' })
  ElMessage.success('签到成功')
}
async function onCancel(row) {
  try {
    await ElMessageBox.confirm(`确认取消报名「${row.activity_name}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  await api.cancelRegistration(row.activity)
  ElMessage.success('已取消报名')
  load()
}

onMounted(load)
</script>
