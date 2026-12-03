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
      <el-table-column label="适用场地类型" width="150">
        <template #default="{ row }">{{ venueTypeMap[row.venue_type] || row.venue_type || '不限' }}</template>
      </el-table-column>
      <el-table-column label="配套设备" min-width="300">
        <template #default="{ row }">
          <el-tag v-for="item in row.items" :key="item.id" size="small" class="equip-tag" :type="item.is_required ? 'warning' : 'info'">
            {{ item.equipment_name }} × {{ item.quantity }}<span v-if="item.is_required">（必选）</span>
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑模板' : '新增模板'" width="620px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="模板名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="适用场地类型">
          <el-select v-model="form.venue_type" placeholder="不限" clearable style="width: 100%">
            <el-option label="教室" value="CLASSROOM" />
            <el-option label="报告厅" value="AUDITORIUM" />
            <el-option label="会议室" value="MEETING_ROOM" />
            <el-option label="操场/户外" value="PLAYGROUND" />
          </el-select>
        </el-form-item>

        <el-form-item label="配套设备" prop="items">
          <div class="item-editor">
            <div v-for="(item, index) in form.items" :key="index" class="item-row">
              <el-select v-model="item.equipment" placeholder="选择设备" style="flex: 1">
                <el-option v-for="e in availableEquipment(item)" :key="e.id" :label="`${e.name}（余${e.available_count}）`" :value="e.id" />
              </el-select>
              <el-input-number v-model="item.quantity" :min="1" :max="99" />
              <el-checkbox v-model="item.is_required">必选</el-checkbox>
              <el-button link type="danger" @click="removeItem(index)">移除</el-button>
            </div>
            <el-button plain size="small" @click="addItem">+ 添加设备</el-button>
            <div class="form-tip">一个模板可以包含多台设备，例如会议模板：投影仪 + 无线麦克风 + 会议摄像头。</div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const venueTypeMap = { CLASSROOM: '教室', AUDITORIUM: '报告厅', MEETING_ROOM: '会议室', PLAYGROUND: '操场/户外' }
const rows = ref([])
const equipmentList = ref([])
const query = reactive({ search: '', venue_type: '' })
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const formRef = ref()
const form = reactive({ id: null, name: '', venue_type: '', item_type: 'EQUIPMENT', items: [] })
const rules = {
  name: [{ required: true, message: '请输入模板名称', trigger: 'blur' }],
  items: [{
    validator: (rule, value, callback) => {
      if (!form.items.length) return callback(new Error('至少添加一个设备'))
      if (form.items.some(i => !i.equipment)) return callback(new Error('请为每一行选择设备'))
      callback()
    },
    trigger: 'change',
  }],
}

function availableEquipment(row) {
  const selected = new Set(form.items.filter(i => i !== row).map(i => i.equipment))
  return equipmentList.value.filter(e => !selected.has(e.id))
}

function addItem() {
  const used = new Set(form.items.map(i => i.equipment))
  const first = equipmentList.value.find(e => !used.has(e.id))
  if (!first) return ElMessage.warning('没有更多可添加的设备')
  form.items.push({ equipment: first.id, quantity: 1, is_required: false })
}

function removeItem(index) {
  form.items.splice(index, 1)
}

async function load() {
  loading.value = true
  try {
    const params = { page_size: 100 }
    if (query.search) params.search = query.search
    if (query.venue_type) params.venue_type = query.venue_type
    const data = await api.getBundleTemplates(params)
    rows.value = data.results || data
  } finally {
    loading.value = false
  }
}

function reset() {
  Object.assign(query, { search: '', venue_type: '' })
  load()
}

function openDialog(row) {
  if (row) {
    form.id = row.id
    form.name = row.name
    form.venue_type = row.venue_type
    form.item_type = row.item_type || 'EQUIPMENT'
    form.items = (row.items || []).map(i => ({
      equipment: i.equipment,
      quantity: i.quantity,
      is_required: i.is_required,
    }))
  } else {
    Object.assign(form, { id: null, name: '', venue_type: '', items: [] })
  }
  dialogVisible.value = true
}

async function onSave() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = {
      name: form.name,
      venue_type: form.venue_type,
      item_type: 'EQUIPMENT',
      items: form.items.map(i => ({
        equipment: i.equipment,
        quantity: i.quantity,
        is_required: i.is_required,
      })),
    }
    if (form.id) await api.updateBundleTemplate(form.id, payload)
    else await api.createBundleTemplate(payload)
    ElMessage.success('保存成功')
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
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

<style scoped>
.equip-tag { margin: 3px 6px 3px 0; }
.item-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.item-editor { width: 100%; }
.form-tip { color: #94a3b8; font-size: 12px; margin-top: 6px; }
</style>
