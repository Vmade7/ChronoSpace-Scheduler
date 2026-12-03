<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">场地使用确认</div>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索活动/场地/组织者" clearable style="width: 260px" @keyup.enter="load" @clear="load" />
      <el-select v-model="query.status" placeholder="使用状态" clearable style="width: 150px" @change="load">
        <el-option label="待确认" value="PENDING" />
        <el-option label="已确认" value="CONFIRMED" />
        <el-option label="爽约" value="NO_SHOW" />
      </el-select>
      <el-button @click="load"><el-icon><Search /></el-icon> 查询</el-button>
      <el-button @click="reset">重置</el-button>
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
      <el-table-column label="操作" width="230">
        <template #default="{ row }">
          <el-button v-if="row.status === 'PENDING'" size="small" type="success" @click="onConfirm(row)">确认使用</el-button>
          <el-button v-if="row.status === 'PENDING'" size="small" type="danger" plain @click="onNoShow(row)">标记爽约</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const loading = ref(false)
const query = reactive({ search: '', status: '' })

async function load() {
  loading.value = true
  try {
    const params = { page_size: 100 }
    if (query.search) params.search = query.search
    if (query.status) params.status = query.status
    const data = await api.getUsageLogs(params)
    rows.value = data.results || data
  } finally {
    loading.value = false
  }
}

function reset() {
  Object.assign(query, { search: '', status: '' })
  load()
}

async function onConfirm(row) {
  await api.confirmUsage({ activity_id: row.activity })
  ElMessage.success('已确认使用')
  load()
}

async function onNoShow(row) {
  let value
  try {
    const result = await ElMessageBox.prompt(
      `确认将活动「${row.activity_name}」标记为爽约？请填写原因。`,
      '标记爽约',
      {
        inputType: 'textarea',
        inputPlaceholder: '例如：组织者未到场、活动未实际使用场地',
        inputValidator: (v) => (v && v.trim() ? true : '爽约原因不能为空'),
      },
    )
    value = result.value
  } catch {
    return
  }
  await api.noShowUsage({ activity_id: row.activity, no_show_reason: value.trim() })
  ElMessage.success('已标记爽约')
  load()
}

onMounted(load)
</script>
