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

    <el-table :data="rows" v-loading="loading" border style="width: 100%">
      <el-table-column prop="username" label="学号/工号" min-width="140" />
      <el-table-column prop="name" label="姓名" min-width="120" />
      <el-table-column label="身份" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="row.role === 'ADMIN' ? 'danger' : row.role === 'TEACHER' ? 'warning' : 'info'">
            {{ row.role_display || row.role }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="department" label="学院/部门" min-width="180" />
      <el-table-column label="组织权限" width="130">
        <template #default="{ row }">
          <el-tag v-if="row.is_organizer" size="small" type="success">已授权</el-tag>
          <span v-else class="muted">未授权</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button v-if="!row.is_organizer && row.role !== 'ADMIN'" size="small" type="primary" plain @click="onGrant(row)">授予组织权限</el-button>
          <el-button v-if="row.is_organizer && row.role !== 'ADMIN'" size="small" type="warning" plain @click="onRevoke(row)">撤销组织权限</el-button>
          <el-button size="small" @click="onResetPwd(row)">重置密码</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="query.page" v-model:page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>

    <el-dialog v-model="importVisible" title="导入人员台账" width="640px" class="ledger-dialog">
      <div class="guide-card">
        <div class="guide-head">
          <div class="guide-icon"><el-icon><InfoFilled /></el-icon></div>
          <div>
            <div class="guide-title">导入说明</div>
            <div class="guide-desc">支持 CSV / XLSX，第一行必须是表头；按“学号/工号 + 姓名”匹配人员。</div>
          </div>
        </div>

        <div class="column-table">
          <div class="column-row column-header">
            <span>列名</span><span>含义</span><span>示例</span>
          </div>
          <div class="column-row">
            <code>identifier</code><span>学号 / 工号</span><span>S2024001</span>
          </div>
          <div class="column-row">
            <code>name</code><span>真实姓名</span><span>张三</span>
          </div>
          <div class="column-row">
            <code>person_type</code><span>STUDENT / TEACHER</span><span>STUDENT</span>
          </div>
          <div class="column-row">
            <code>department</code><span>学院 / 部门</span><span>计算机学院</span>
          </div>
        </div>

        <div class="guide-footer">
          <span>导入只建立人员台账，不会自动授予组织权限。</span>
          <el-button link type="primary" @click="downloadTemplate">
            <el-icon><Download /></el-icon> 下载 CSV 模板
          </el-button>
        </div>
      </div>

      <el-upload class="ledger-upload" drag :show-file-list="false" :http-request="onImport" accept=".csv,.xlsx">
        <div class="upload-inner">
          <div class="upload-icon"><el-icon><UploadFilled /></el-icon></div>
          <div class="upload-title">拖拽台账文件到这里</div>
          <div class="upload-sub">或 <em>点击选择文件</em> · CSV / XLSX</div>
        </div>
      </el-upload>
      <div v-if="importResult" class="import-result" :class="{ 'import-error': importFailed }">{{ importResult }}</div>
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
const importFailed = ref(false)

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
function downloadTemplate() {
  const rows = [
    ['identifier', 'name', 'person_type', 'department'],
    ['S2024001', '张三', 'STUDENT', '计算机学院'],
    ['T2024001', '李老师', 'TEACHER', '计算机学院'],
  ]
  const csv = '\ufeff' + rows.map(row => row.join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = '人员台账模板.csv'
  link.click()
  URL.revokeObjectURL(url)
}

async function onImport(options) {
  importFailed.value = false
  try {
    const res = await api.importLedger(options.file)
    const created = Number(res.created || 0)
    const updated = Number(res.updated || 0)
    const errors = res.errors || []
    const summary = `新增 ${created} 条，更新 ${updated} 条`

    if (errors.length) {
      importFailed.value = true
      importResult.value = `${summary}；错误：${errors.slice(0, 5).join('；')}`
      ElMessage.error(`导入未完成：${errors[0]}`)
      return
    }
    if (created + updated === 0) {
      importFailed.value = true
      importResult.value = '没有读取到有效台账行，请检查第一行表头和内容。'
      ElMessage.warning('没有读取到有效台账行')
      return
    }

    importResult.value = summary
    ElMessage.success(`台账导入完成：${summary}`)
    importVisible.value = false
    load()
  } catch (e) {
    importFailed.value = true
    importResult.value = e?.response?.data?.message || '导入失败，请检查文件格式'
  }
}
onMounted(load)
</script>

<style scoped>
.muted { color: #94a3b8; font-size: 12px; }
.import-result { margin-top: 16px; color: #475569; font-size: 13px; line-height: 1.7; }
.import-error { color: #dc2626; background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 10px 12px; }

.guide-card {
  border: 1px solid #fed7aa;
  border-radius: 12px;
  padding: 16px;
  background: linear-gradient(135deg, #fff7ed 0%, #fffbeb 100%);
  margin-bottom: 18px;
}
.guide-head { display: flex; gap: 10px; align-items: flex-start; }
.guide-icon {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #b45309;
  background: #ffedd5;
  flex: none;
}
.guide-title { font-size: 14px; font-weight: 700; color: #7c2d12; }
.guide-desc { font-size: 12px; line-height: 1.7; color: #9a3412; margin-top: 3px; }
.column-table {
  margin-top: 12px;
  border: 1px solid #fde3c2;
  border-radius: 8px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.72);
}
.column-row {
  display: grid;
  grid-template-columns: 1.1fr 1.4fr 1fr;
  gap: 8px;
  padding: 8px 12px;
  font-size: 12px;
  color: #475569;
  border-top: 1px solid #fde3c2;
}
.column-row:first-child { border-top: 0; }
.column-header { background: #ffedd5; color: #9a3412; font-weight: 600; }
.column-row code { color: #b45309; font-size: 12px; }
.guide-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
  font-size: 12px;
  color: #9a3412;
}
.ledger-upload :deep(.el-upload-dragger) {
  border: 1.5px dashed #fbbf24;
  border-radius: 12px;
  background: #fffdf8;
  padding: 28px 16px;
  transition: all .2s ease;
}
.ledger-upload :deep(.el-upload-dragger:hover) {
  border-color: #f59e0b;
  background: #fffbeb;
}
.upload-inner { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.upload-icon {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #ffedd5;
  color: #d97706;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
}
.upload-title { font-size: 14px; font-weight: 600; color: #334155; }
.upload-sub { font-size: 12px; color: #94a3b8; }
.upload-sub em { color: #d97706; font-style: normal; font-weight: 600; }
</style>
