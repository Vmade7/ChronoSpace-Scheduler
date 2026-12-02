<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">设备管理</div>
      <el-button type="primary" @click="openDialog()"><el-icon><Plus /></el-icon> 新增设备</el-button>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索设备名称/编号/位置" clearable style="width: 240px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.type" placeholder="设备类型" clearable style="width: 150px" @change="reload">
        <el-option v-for="(t, k) in typeMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-select v-model="query.status" placeholder="状态" clearable style="width: 140px" @change="reload">
        <el-option v-for="(t, k) in statusMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-button @click="reload"><el-icon><Search /></el-icon> 查询</el-button>
      <el-button @click="reset">重置</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="名称" width="160" />
      <el-table-column prop="code" label="编号" width="100" />
      <el-table-column label="类型" width="120">
        <template #default="{ row }">{{ typeMap[row.type] }}</template>
      </el-table-column>
      <el-table-column prop="total_count" label="总数量" width="90" />
      <el-table-column prop="available_count" label="可用数量" width="90" />
      <el-table-column prop="location" label="存放位置" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'AVAILABLE' ? 'success' : 'warning'" size="small">
            {{ { AVAILABLE: '可用', MAINTENANCE: '维护中', LOST: '丢失' }[row.status] }}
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

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑设备' : '新增设备'" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="编号"><el-input v-model="form.code" /></el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="form.type"><el-option v-for="(t,k) in typeMap" :key="k" :label="t" :value="k" /></el-select>
        </el-form-item>
        <el-form-item label="总数量"><el-input-number v-model="form.total_count" :min="0" /></el-form-item>
        <el-form-item label="可用数量"><el-input-number v-model="form.available_count" :min="0" /></el-form-item>
        <el-form-item label="存放位置"><el-input v-model="form.location" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status">
            <el-option label="可用" value="AVAILABLE" />
            <el-option label="维护中" value="MAINTENANCE" />
            <el-option label="丢失" value="LOST" />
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

const typeMap = { PROJECTOR: '投影仪', SOUND_SYSTEM: '音响系统', MICROPHONE: '麦克风', COMPUTER: '电脑', OTHER: '其他' }
const statusMap = { AVAILABLE: '可用', MAINTENANCE: '维护中', LOST: '丢失' }
const rows = ref([])
const total = ref(0)
const query = reactive({ search: '', type: '', status: '', page: 1, page_size: 10 })
const loading = ref(false)
const dialogVisible = ref(false)
const formRef = ref()
const form = reactive({ id: null, name: '', code: '', type: 'OTHER', total_count: 0, available_count: 0, location: '', status: 'AVAILABLE' })
const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }], type: [{ required: true, message: '请选择类型', trigger: 'change' }] }

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.type) params.type = query.type
    if (query.status) params.status = query.status
    const data = await api.getEquipment(params)
    rows.value = data.results
    total.value = data.count
  } finally { loading.value = false }
}

function reload() { query.page = 1; load() }
function reset() {
  Object.assign(query, { search: '', type: '', status: '', page: 1 })
  load()
}

function openDialog(row) {
  if (row) Object.assign(form, row)
  else Object.assign(form, { id: null, name: '', code: '', type: 'OTHER', total_count: 0, available_count: 0, location: '', status: 'AVAILABLE' })
  dialogVisible.value = true
}
async function onSave() {
  await formRef.value.validate()
  const payload = { ...form }
  delete payload.id
  if (form.id) await api.updateEquipment(form.id, payload)
  else await api.createEquipment(payload)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}
async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除设备「${row.name}」？`, '提示', { type: 'warning' })
  await api.deleteEquipment(row.id)
  ElMessage.success('已删除')
  load()
}
onMounted(load)
</script>
