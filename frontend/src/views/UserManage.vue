<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <div class="page-title">用户与授权</div>
        <div class="page-subtitle">身份来自人员台账；组织活动权限由管理员单独授予或撤销</div>
      </div>
      <el-button type="primary" @click="importVisible = true">
        <el-icon><Upload /></el-icon> 导入人员台账
      </el-button>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索学号/工号、姓名、学院" clearable style="width: 260px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.role" placeholder="身份" clearable style="width: 140px" @change="reload">
        <el-option label="学生" value="STUDENT" />
        <el-option label="教师" value="TEACHER" />
        <el-option label="管理员" value="ADMIN" />
      </el-select>
      <el-button @click="reload">查询</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="username" label="学号/工号" width="130" />
      <el-table-column prop="name" label="姓名" width="110" />
      <el-table-column label="身份" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="row.role === 'ADMIN' ? 'danger' : row.role === 'TEACHER' ? 'warning' : 'info'">
            {{ row.role_display || row.role }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="department" label="学院/部门" width="160" />
      <el-table-column label="组织权限" width="130">
        <template #default="{ row }">
          <el-tag v-if="row.is_organizer" size="small" type="success">已授权</el-tag>
          <span v-else class="muted">未授权</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">{{ row.is_active ? '正常' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="300" fixed="right">
        <template #default="{ row }">
          <el-button v-if="!row.is_organizer && row.role !== 'ADMIN'" size="small" type="primary" plain @click="onGrant(row)">授予组织权限</el-button>
          <el-button v-if="row.is_organizer && row.role !== 'ADMIN'" size="small" type="warning" plain @click="onRevoke(row)">撤销组织权限</el-button>
          <el-button size="small" @click="onResetPwd(row)">重置密码</el-button>
          <el-button size="small" :type="row.is_active ? 'danger' : 'success'" @click="onToggleActive(row)">
            {{ row.is_active ? '禁用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="query.page" v-model:page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>

    <el-dialog v-model="importVisible" title="导入人员台账" width="520px">
      <el-alert type="info" :closable="false" show-icon style="margin-bottom: 16px">
        支持 CSV/XLSX，列名：identifier（学号/工号）、name（姓名）、person_type（STUDENT/TEACHER）、department（学院/部门）。
      </el-alert>
      <el-upload drag :show-file-list="false" :http-request="onImport" accept=".csv,.xlsx">
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">拖拽文件到此处，或 <em>点击选择</em></div>
      </el-upload>
      <div v-if="importResult" class="import-result">{{ importResult }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const total = ref(0)
const loading = ref(false)
const query = reactive({ search: '', role: '', page: 1, page_size: 10 })
const importVisible = ref(false)
const importResult = ref('')

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.role) params.role = query.role
    const data = await api.getUsers(params)
    rows.value = data.results
    total.value = data.count
  } finally { loading.value = false }
}
function reload() { query.page = 1; load() }

async function onGrant(row) {
  let value = ''
  try {
    const result = await ElMessageBox.prompt(`授予「${row.name || row.username}」组织活动权限`, '授予权限', {
      inputType: 'textarea', inputPlaceholder: '授权原因（可选）', inputValue: '',
    })
    value = result.value || ''
  } catch { return }
  await api.grantOrganizer(row.id, value)
  ElMessage.success('已授予组织权限')
  load()
}
async function onRevoke(row) {
  let value = ''
  try {
    const result = await ElMessageBox.prompt(`撤销「${row.name || row.username}」的组织权限，其草稿会被锁定`, '撤销权限', {
      inputType: 'textarea', inputPlaceholder: '撤销原因（建议填写）', inputValue: '',
    })
    value = result.value || ''
  } catch { return }
  await api.revokeOrganizer(row.id, value)
  ElMessage.success('已撤销组织权限')
  load()
}
async function onResetPwd(row) {
  const { value } = await ElMessageBox.prompt(`为用户「${row.username}」设置新密码`, '重置密码', {
    inputType: 'password', inputPattern: /^.{6,}$/, inputErrorMessage: '密码至少6位',
  })
  await api.resetUserPassword(row.id, value)
  ElMessage.success('密码已重置')
}
async function onToggleActive(row) {
  await api.toggleUserActive(row.id)
  ElMessage.success(row.is_active ? '已禁用' : '已启用')
  load()
}
async function onImport(options) {
  const res = await api.importLedger(options.file)
  importResult.value = res.message || `新增 ${res.created}，更新 ${res.updated}`
  if (res.errors && res.errors.length) {
    importResult.value += `；错误：${res.errors.slice(0, 3).join('；')}`
  }
  importVisible.value = false
  ElMessage.success('台账导入完成')
  load()
}
onMounted(load)
</script>

<style scoped>
.muted { color: #94a3b8; font-size: 12px; }
.import-result { margin-top: 16px; color: #475569; font-size: 13px; }
</style>
