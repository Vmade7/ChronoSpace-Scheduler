<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">场地资源管理</div>
      <el-button type="primary" @click="openDialog()"><el-icon><Plus /></el-icon> 新增场地</el-button>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索场地名称/编号" clearable style="width: 220px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.type" placeholder="类型" clearable style="width: 140px" @change="reload">
        <el-option label="教室" value="CLASSROOM" />
        <el-option label="报告厅" value="AUDITORIUM" />
        <el-option label="操场" value="PLAYGROUND" />
        <el-option label="会议室" value="MEETING_ROOM" />
      </el-select>
      <el-select v-model="query.status" placeholder="状态" clearable style="width: 140px" @change="reload">
        <el-option label="可用" value="AVAILABLE" />
        <el-option label="维护中" value="MAINTENANCE" />
        <el-option label="已占用" value="OCCUPIED" />
      </el-select>
      <el-button @click="reload">查询</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="名称" width="140" />
      <el-table-column prop="code" label="编号" width="90" />
      <el-table-column label="类型" width="110">
        <template #default="{ row }">{{ typeMap[row.type] }}</template>
      </el-table-column>
      <el-table-column prop="capacity" label="容量" width="80" />
      <el-table-column prop="location" label="位置" />
      <el-table-column label="设备" width="200">
        <template #default="{ row }">
          <el-tag v-if="row.has_projector" size="small">投影</el-tag>
          <el-tag v-if="row.has_sound" size="small">音响</el-tag>
          <el-tag v-if="row.has_ac" size="small">空调</el-tag>
          <el-tag v-if="row.has_microphone" size="small">麦克风</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'AVAILABLE' ? 'success' : row.status === 'MAINTENANCE' ? 'warning' : 'info'" size="small">
            {{ { AVAILABLE: '可用', MAINTENANCE: '维护中', OCCUPIED: '已占用' }[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="query.page" v-model:page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑场地' : '新增场地'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="编号"><el-input v-model="form.code" /></el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="form.type"><el-option v-for="(t,k) in typeMap" :key="k" :label="t" :value="k" /></el-select>
        </el-form-item>
        <el-form-item label="容量"><el-input-number v-model="form.capacity" :min="0" /></el-form-item>
        <el-form-item label="位置"><el-input v-model="form.location" /></el-form-item>
        <el-form-item label="设备">
          <el-checkbox v-model="form.has_projector">投影仪</el-checkbox>
          <el-checkbox v-model="form.has_sound">音响</el-checkbox>
          <el-checkbox v-model="form.has_ac">空调</el-checkbox>
          <el-checkbox v-model="form.has_microphone">麦克风</el-checkbox>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status">
            <el-option label="可用" value="AVAILABLE" />
            <el-option label="维护中" value="MAINTENANCE" />
            <el-option label="已占用" value="OCCUPIED" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const typeMap = { CLASSROOM: '教室', AUDITORIUM: '报告厅', PLAYGROUND: '操场', MEETING_ROOM: '会议室' }
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const query = reactive({ search: '', type: '', status: '', page: 1, page_size: 10 })
const dialogVisible = ref(false)
const formRef = ref()
const form = reactive({ id: null, name: '', code: '', type: 'CLASSROOM', capacity: 0, location: '', has_projector: false, has_sound: false, has_ac: false, has_microphone: false, status: 'AVAILABLE' })
const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }], type: [{ required: true, message: '请选择类型', trigger: 'change' }] }

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.type) params.type = query.type
    if (query.status) params.status = query.status
    const data = await api.getVenues(params)
    rows.value = data.results
    total.value = data.count
  } finally { loading.value = false }
}
function reload() { query.page = 1; load() }

function openDialog(row) {
  if (row) Object.assign(form, row)
  else Object.assign(form, { id: null, name: '', code: '', type: 'CLASSROOM', capacity: 0, location: '', has_projector: false, has_sound: false, has_ac: false, has_microphone: false, status: 'AVAILABLE' })
  dialogVisible.value = true
}

async function onSave() {
  await formRef.value.validate()
  const payload = { ...form }
  delete payload.id
  if (form.id) await api.updateVenue(form.id, payload)
  else await api.createVenue(payload)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除场地「${row.name}」？`, '提示', { type: 'warning' })
  await api.deleteVenue(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(load)
</script>
