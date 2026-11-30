<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">系统审计日志</div>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索操作人" clearable style="width: 200px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.operation" placeholder="操作类型" clearable style="width: 150px" @change="reload">
        <el-option v-for="(t, k) in opMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-select v-model="query.target_type" placeholder="目标类型" clearable style="width: 150px" @change="reload">
        <el-option v-for="(t, k) in targetMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-button @click="reload">查询</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="created_at" label="时间" width="180" />
      <el-table-column prop="operator" label="操作人" width="120" />
      <el-table-column label="操作" width="120">
        <template #default="{ row }">{{ opMap[row.operation] || row.operation }}</template>
      </el-table-column>
      <el-table-column label="目标" width="160">
        <template #default="{ row }">{{ targetMap[row.target_type] || row.target_type }} #{{ row.target_id }}</template>
      </el-table-column>
      <el-table-column prop="ip_address" label="IP" width="140" />
    </el-table>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="query.page" v-model:page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import * as api from '../api'

const rows = ref([])
const total = ref(0)
const loading = ref(false)
const query = reactive({ search: '', operation: '', target_type: '', page: 1, page_size: 10 })
const opMap = { CREATE: '新增', UPDATE: '修改', DELETE: '删除', APPROVE: '审批通过', REJECT: '审批驳回', CANCEL: '取消', CHECKIN: '签到' }
const targetMap = { ACTIVITY: '活动', VENUE: '场地', EQUIPMENT: '设备', USER: '用户' }

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.operation) params.operation = query.operation
    if (query.target_type) params.target_type = query.target_type
    const data = await api.getAuditLogs(params)
    rows.value = data.results
    total.value = data.count
  } finally { loading.value = false }
}
function reload() { query.page = 1; load() }
onMounted(load)
</script>
