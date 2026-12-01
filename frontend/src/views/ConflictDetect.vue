<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">冲突检测中心</div>
    </div>

    <el-form inline>
      <el-form-item label="场地">
        <el-select v-model="form.venue_id" placeholder="选择场地" filterable clearable style="width: 200px">
          <el-option v-for="v in venues" :key="v.id" :label="v.name" :value="v.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="日期">
        <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" />
      </el-form-item>
      <el-form-item label="开始时间">
        <el-time-picker v-model="form.start_time" value-format="HH:mm" />
      </el-form-item>
      <el-form-item label="结束时间">
        <el-time-picker v-model="form.end_time" value-format="HH:mm" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="onCheck"><el-icon><Warning /></el-icon> 执行冲突检测</el-button>
      </el-form-item>
    </el-form>

    <el-alert v-if="checked" :type="hasConflict ? 'error' : 'success'" :closable="false" show-icon style="margin-bottom: 16px">
      <template #title>{{ hasConflict ? `检测到 ${conflictDetails.length || conflicts.length} 条冲突` : '该时段无冲突' }}</template>
      <div v-for="(c, i) in conflictDetails" :key="i">
        {{ severityText(c.severity) }}：{{ c.message }}
        <span v-if="c.suggestion" class="suggestion">（{{ c.suggestion }}）</span>
      </div>
    </el-alert>

    <el-table :data="conflicts" border>
      <el-table-column prop="name" label="冲突活动" min-width="160" />
      <el-table-column prop="organizer_name" label="组织者" width="120" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="start_time" label="开始" width="90" />
      <el-table-column prop="end_time" label="结束" width="90" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <el-divider content-position="left">冲突裁决台</el-divider>

    <el-table :data="conflictLogs" v-loading="logsLoading" border>
      <el-table-column prop="activity_name" label="活动" min-width="160" />
      <el-table-column label="冲突类型" width="140">
        <template #default="{ row }">{{ typeLabel(row.conflict_type) }}</template>
      </el-table-column>
      <el-table-column label="级别" width="90">
        <template #default="{ row }">
          <el-tag :type="row.severity === 'ERROR' ? 'danger' : 'warning'" size="small">{{ severityText(row.severity) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="conflict_with_activity_name" label="冲突对象" width="160">
        <template #default="{ row }">{{ row.conflict_with_activity_name || '—' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">{{ resultLabel(row.resolution_result) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <template v-if="row.resolution_result === 'PENDING_MANUAL'">
            <el-button size="small" type="success" @click="resolve(row, 'ALLOWED')">允许</el-button>
            <el-button size="small" type="danger" @click="resolve(row, 'REJECTED')">拒绝</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const venues = ref([])
const checked = ref(false)
const hasConflict = ref(false)
const conflicts = ref([])
const conflictDetails = ref([])
const form = reactive({ venue_id: null, date: '', start_time: '', end_time: '' })

const conflictLogs = ref([])
const logsLoading = ref(false)

const conflictTypeMap = {
  VENUE_OVERLAP: '场地时间重叠',
  EQUIPMENT_SHORTAGE: '设备不足',
  CAPACITY_EXCEEDED: '人数超容量',
  VENUE_MAINTENANCE: '场地维护中',
  ORGANIZER_OVERLAP: '组织者时段冲突',
}
function typeLabel(t) { return conflictTypeMap[t] || t || '冲突' }
function severityText(s) { return { ERROR: '严重冲突', WARNING: '提醒', INFO: '提示' }[s] || '提醒' }
const resultMap = { PENDING_MANUAL: '待裁决', ALLOWED: '已允许', REJECTED: '已拒绝' }
function resultLabel(r) { return resultMap[r] || r }

async function onCheck() {
  if (!form.date || !form.start_time || !form.end_time) return ElMessage.warning('请填写日期和时间')
  const res = await api.checkConflict(form)
  checked.value = true
  hasConflict.value = res.has_conflict
  conflicts.value = res.conflicts || []
  conflictDetails.value = res.conflict_details || []
}

async function loadLogs() {
  logsLoading.value = true
  try {
    const data = await api.getConflictLogs({ page_size: 100 })
    conflictLogs.value = data.results || data
  } finally {
    logsLoading.value = false
  }
}

async function resolve(row, result) {
  let reason = ''
  if (result === 'REJECTED') {
    const { value } = await ElMessageBox.prompt('请输入拒绝原因（拒绝后将同时驳回该活动）', '拒绝冲突', { inputType: 'textarea' })
    reason = value
  } else {
    try {
      await ElMessageBox.confirm('确认允许该冲突？', '允许冲突', { type: 'warning' })
    } catch {
      return
    }
  }
  await api.resolveConflict(row.id, { resolution_result: result, reason })
  ElMessage.success('已裁决')
  loadLogs()
}

onMounted(async () => {
  const data = await api.getVenues({ page_size: 100 })
  venues.value = data.results || data
  loadLogs()
})
</script>

<style scoped>
.suggestion { color: #909399; font-size: 12px; }
</style>
