<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">场地使用确认</div>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="activity_name" label="活动" min-width="160" />
      <el-table-column prop="venue_name" label="场地" width="140" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'CONFIRMED' ? 'success' : row.status === 'NO_SHOW' ? 'danger' : 'warning'" size="small">
            {{ { PENDING: '待确认', CONFIRMED: '已确认', NO_SHOW: '爽约' }[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="confirmed_at" label="确认时间" width="180" />
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button v-if="row.status === 'PENDING'" size="small" type="success" @click="onConfirm(row)">确认使用</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await api.getUsageLogs({ page_size: 100 })
    rows.value = data.results || data
  } finally {
    loading.value = false
  }
}

async function onConfirm(row) {
  await api.confirmUsage({ activity_id: row.activity })
  ElMessage.success('已确认使用')
  load()
}

onMounted(load)
</script>
