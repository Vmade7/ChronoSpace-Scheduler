<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">捆绑模板管理</div>
      <el-button type="primary" @click="openDialog()"><el-icon><Plus /></el-icon> 新增模板</el-button>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索模板名称" clearable style="width: 240px" @keyup.enter="load" @clear="load" />
      <el-select v-model="query.venue_type" placeholder="适用场地类型" clearable style="width: 170px" @change="load">
        <el-option label="教室" value="CLASSROOM" />
        <el-option label="报告厅" value="AUDITORIUM" />
        <el-option label="会议室" value="MEETING_ROOM" />
      </el-select>
      <el-button @click="load"><el-icon><Search /></el-icon> 查询</el-button>
      <el-button @click="reset">重置</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="模板名称" width="180" />
      <el-table-column prop="venue_type" label="适用场地类型" width="150" />
      <el-table-column prop="item_name" label="设备" width="160" />
      <el-table-column prop="quantity" label="默认数量" width="100" />
      <el-table-column label="是否必选" width="100">
        <template #default="{ row }"><el-tag :type="row.is_required ? 'danger' : 'info'" size="small">{{ row.is_required ? '必选' : '可选' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑模板' : '新增模板'" width="460px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="模板名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="适用场地类型">
          <el-select v-model="form.venue_type" placeholder="不限" clearable style="width: 100%">
            <el-option label="教室" value="CLASSROOM" />
            <el-option label="报告厅" value="AUDITORIUM" />
            <el-option label="会议室" value="MEETING_ROOM" />
          </el-select>
        </el-form-item>
        <el-form-item label="设备" prop="item">
          <el-select v-model="form.item" style="width: 100%">
            <el-option v-for="e in equipmentList" :key="e.id" :label="e.name" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="默认数量"><el-input-number v-model="form.quantity" :min="1" /></el-form-item>
        <el-form-item label="是否必选"><el-switch v-model="form.is_required" /></el-form-item>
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

const rows = ref([])
const equipmentList = ref([])
const query = reactive({ search: '', venue_type: '' })
const loading = ref(false)
const dialogVisible = ref(false)
const formRef = ref()
const form = reactive({ id: null, name: '', venue_type: '', item: null, quantity: 1, is_required: false })
const rules = { name: [{ required: true, message: '请输入模板名称', trigger: 'blur' }], item: [{ required: true, message: '请选择设备', trigger: 'change' }] }

async function load() {
  loading.value = true
  try {
    const params = { page_size: 100 }
    if (query.search) params.search = query.search
    if (query.venue_type) params.venue_type = query.venue_type
    const data = await api.getBundleTemplates(params)
    rows.value = data.results || data
  } finally { loading.value = false }
}

function reset() {
  Object.assign(query, { search: '', venue_type: '' })
  load()
}

function openDialog(row) {
  if (row) Object.assign(form, { id: row.id, name: row.name, venue_type: row.venue_type, item: row.item, quantity: row.quantity, is_required: row.is_required })
  else Object.assign(form, { id: null, name: '', venue_type: '', item: null, quantity: 1, is_required: false })
  dialogVisible.value = true
}

async function onSave() {
  await formRef.value.validate()
  const payload = { name: form.name, venue_type: form.venue_type, item: form.item, quantity: form.quantity, is_required: form.is_required }
  if (form.id) await api.updateBundleTemplate(form.id, payload)
  else await api.createBundleTemplate(payload)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除模板「${row.name}」？`, '提示', { type: 'warning' })
  await api.deleteBundleTemplate(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  load()
  const eq = await api.getEquipment({ page_size: 100 })
  equipmentList.value = eq.results || eq
})
</script>
