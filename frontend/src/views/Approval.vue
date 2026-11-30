<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">审批管理</div>
    </div>

    <el-tabs v-model="activeTab" @tab-change="reload">
      <el-tab-pane label="待审批" name="PENDING" />
      <el-tab-pane label="已通过" name="APPROVED" />
      <el-tab-pane label="已驳回" name="REJECTED" />
    </el-tabs>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="活动名称" min-width="160" />
      <el-table-column prop="organizer_name" label="申请人" width="120" />
      <el-table-column prop="venue_name" label="场地" width="140" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="start_time" label="开始" width="92" />
      <el-table-column prop="end_time" label="结束" width="92" />
      <el-table-column prop="attendees" label="人数" width="70" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/activities/${row.id}`)">详情</el-button>
          <template v-if="row.status === 'PENDING'">
            <el-button size="small" type="success" @click="doApprove(row)">通过</el-button>
            <el-button size="small" type="danger" @click="doReject(row)">驳回</el-button>
          </template>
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
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'
import { showConflictError } from '../utils/conflict'

const activeTab = ref('PENDING')
const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await api.getActivities({ status: activeTab.value, page: page.value, page_size: pageSize.value })
    rows.value = data.results
    total.value = data.count
  } finally {
    loading.value = false
  }
}
function reload() { page.value = 1; load() }

async function doApprove(row) {
  try {
    await api.approveActivity(row.id, '')
    ElMessage.success('已通过')
    load()
  } catch (e) {
    await showConflictError(e)
  }
}
async function doReject(row) {
  const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { inputType: 'textarea' })
  await api.rejectActivity(row.id, value)
  ElMessage.success('已驳回')
  load()
}

onMounted(load)
</script>
