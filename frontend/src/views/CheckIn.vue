<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">签到管理</div>
    </div>

    <!-- 手动签到 -->
    <el-form inline>
      <el-form-item label="活动">
        <el-select v-model="checkinForm.activity_id" placeholder="选择活动" filterable style="width: 240px">
          <el-option v-for="a in activities" :key="a.id" :label="a.name" :value="a.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="签到状态">
        <el-select v-model="checkinForm.status" style="width: 120px">
          <el-option label="正常" value="on-time" />
          <el-option label="迟到" value="late" />
          <el-option label="缺勤" value="absent" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="onCheckin">签到</el-button>
      </el-form-item>
    </el-form>

    <el-divider />

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="activity_name" label="活动" min-width="160" />
      <el-table-column prop="user_name" label="姓名" width="120" />
      <el-table-column prop="check_in_time" label="签到时间" width="180" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'on-time' ? 'success' : row.status === 'late' ? 'warning' : 'danger'" size="small">
            {{ { 'on-time': '正常', 'late': '迟到', 'absent': '缺勤' }[row.status] }}
          </el-tag>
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const activities = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const checkinForm = reactive({ activity_id: null, status: 'on-time' })

async function load() {
  loading.value = true
  try {
    const data = await api.getCheckinRecords({ page: page.value, page_size: pageSize.value })
    rows.value = data.results
    total.value = data.count
  } finally {
    loading.value = false
  }
}

async function onCheckin() {
  if (!checkinForm.activity_id) return ElMessage.warning('请选择活动')
  await api.checkin({ activity_id: checkinForm.activity_id, status: checkinForm.status })
  ElMessage.success('签到成功')
  load()
}

onMounted(async () => {
  load()
  const data = await api.getPublicActivities({ page_size: 100 })
  activities.value = data.results || data
})
</script>
