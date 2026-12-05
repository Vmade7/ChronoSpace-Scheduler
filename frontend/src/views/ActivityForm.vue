<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">{{ isEdit ? '编辑活动' : '发布新活动' }}</div>
    </div>

    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" style="max-width: 760px">
      <el-divider content-position="left">基本信息</el-divider>
      <el-form-item label="活动名称" prop="name">
        <el-input v-model="form.name" placeholder="活动名称" />
      </el-form-item>
      <el-form-item label="活动类型" prop="type">
        <el-select v-model="form.type" placeholder="选择类型">
          <el-option v-for="(t, k) in typeMap" :key="k" :label="t" :value="k" />
        </el-select>
      </el-form-item>
      <el-form-item label="参与人数" prop="attendees">
        <el-input-number v-model="form.attendees" :min="1" @change="onTimeChange" />
      </el-form-item>
      <el-form-item label="活动封面">
        <el-upload :show-file-list="false" :http-request="doUpload" accept="image/*">
          <img v-if="form.cover" :src="form.cover" class="cover-preview" />
          <el-button v-else>上传封面图</el-button>
        </el-upload>
      </el-form-item>
      <el-form-item label="活动描述">
        <el-radio-group v-model="editorMode" size="small" style="margin-bottom: 8px">
          <el-radio-button value="edit">Markdown 编辑</el-radio-button>
          <el-radio-button value="preview">预览</el-radio-button>
        </el-radio-group>
        <el-input v-if="editorMode === 'edit'" v-model="form.description" type="textarea" :rows="6" placeholder="支持 Markdown 语法" />
        <div v-else class="markdown-preview" v-html="renderedMarkdown"></div>
      </el-form-item>

      <el-divider content-position="left">时间场地</el-divider>
      <el-form-item label="场地" prop="venue">
        <el-select v-model="form.venue" placeholder="选择场地" clearable filterable @change="onVenueChange">
          <el-option v-for="v in venues" :key="v.id" :label="`${v.name}（容纳${v.capacity}人）`" :value="v.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="日期" prop="date">
        <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" @change="onTimeChange" />
      </el-form-item>
      <el-form-item label="时间" prop="start_time">
        <el-time-picker v-model="form.start_time" value-format="HH:mm" placeholder="开始" @change="onTimeChange" />
        <span style="margin: 0 8px">至</span>
        <el-time-picker v-model="form.end_time" value-format="HH:mm" placeholder="结束" @change="onTimeChange" />
      </el-form-item>
      <el-form-item v-if="conflictChecked">
        <el-alert :type="hasConflict ? 'error' : 'success'" :closable="false" show-icon>
          <template #title>
            {{ hasConflict ? `检测到 ${conflictCount} 条冲突` : '该时段场地无冲突' }}
          </template>
          <div v-if="hasConflict">
            <div v-for="(c, i) in conflictDetails" :key="i">
              · {{ severityText(c.severity) }}：{{ c.message }}
              <span v-if="c.suggestion" class="conflict-suggestion">（{{ c.suggestion }}）</span>
            </div>
            <template v-if="conflictDetails.length === 0">
              <div v-for="c in conflicts" :key="c.id">
                · {{ c.name }}（{{ c.start_time }}-{{ c.end_time }}）
              </div>
            </template>
          </div>
        </el-alert>
      </el-form-item>

      <el-divider content-position="left">设备需求</el-divider>
      <el-form-item label="绑定设备">
        <div class="equip-editor">
          <div v-for="(row, index) in form.equipment_items" :key="index" class="equip-row">
            <el-select v-model="row.equipment" placeholder="选择设备" style="width: 220px" :disabled="!!row.rowId">
              <el-option v-for="e in availableEquipment(row)" :key="e.id" :label="`${e.name}（可用 ${e.available_count}/${e.total_count}）`" :value="e.id" />
            </el-select>
            <el-input-number v-model="row.quantity" :min="1" :max="99" />
            <el-button link type="danger" @click="removeEquipment(index)">移除</el-button>
          </div>
          <el-button v-if="equipmentList.length" plain size="small" @click="addEquipment">+ 添加设备</el-button>
          <div class="form-tip">保存活动后自动绑定；库存不足会提示，可稍后在详情页调整。</div>
        </div>
      </el-form-item>

      <el-divider content-position="left">其他信息</el-divider>
      <el-form-item label="联系人">
        <el-input v-model="form.contact_name" style="width: 200px" placeholder="联系人姓名" />
      </el-form-item>
      <el-form-item label="联系电话">
        <el-input v-model="form.contact_phone" style="width: 200px" placeholder="联系人电话" />
      </el-form-item>
      <el-form-item label="学分时长">
        <el-input-number v-model="form.credit_hours" :min="0" :step="0.5" :precision="1" />
      </el-form-item>

      <el-divider content-position="left">报名设置</el-divider>
      <el-form-item label="开启报名">
        <el-switch v-model="form.registration_enabled" active-text="审批通过后可分享报名" />
      </el-form-item>
      <el-form-item label="审核方式">
        <el-radio-group v-model="form.registration_mode">
          <el-radio-button value="AUTO">自动通过</el-radio-button>
          <el-radio-button value="MANUAL">人工审核</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="报名上限">
        <el-input-number v-model="form.registration_limit" :min="0" :max="9999" />
        <span class="form-inline-tip">0 表示使用预计人数 {{ form.attendees }} 人</span>
      </el-form-item>
      <el-form-item label="报名截止">
        <el-date-picker
          v-model="form.registration_deadline"
          type="datetime"
          value-format="YYYY-MM-DDTHH:mm:ss"
          placeholder="不填则活动开始前截止"
        />
        <span class="form-inline-tip">留空则活动开始时自动截止</span>
      </el-form-item>
      <el-form-item label="开启候补">
        <el-switch v-model="form.waitlist_enabled" active-text="名额满后可进入候补" />
      </el-form-item>

      <el-form-item>
        <template v-if="isChange">
          <el-button type="primary" :loading="saving" @click="save(false)">保存变更</el-button>
          <el-button @click="$router.back()">取消</el-button>
        </template>
        <template v-else>
          <el-button type="info" @click="save(false)">保存草稿</el-button>
          <el-button type="primary" @click="save(true)">提交审核</el-button>
          <el-button @click="$router.back()">取消</el-button>
        </template>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import * as api from '../api'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const isChange = computed(() => route.query.change === '1')

const formRef = ref()
const venues = ref([])
const equipmentList = ref([])
const originalEquipment = ref({})
const editorMode = ref('edit')
const conflictChecked = ref(false)
const saving = ref(false)
const hasConflict = ref(false)
const conflicts = ref([])
const conflictDetails = ref([])
const conflictCount = computed(() => conflictDetails.value.length || conflicts.value.length)

const typeMap = {
  LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演',
  MEETING: '会议', OTHER: '其他',
}

const form = reactive({
  name: '', type: 'LECTURE', attendees: 30, cover: '', description: '',
  venue: null, date: '', start_time: '', end_time: '',
  equipment_items: [],
  contact_name: '', contact_phone: '', credit_hours: 0,
  registration_enabled: true, registration_mode: 'AUTO',
  registration_limit: 0, registration_deadline: null, waitlist_enabled: true,
})

const rules = {
  name: [{ required: true, message: '请输入活动名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  attendees: [{ required: true, message: '请输入参与人数', trigger: 'blur' }],
  venue: [{ required: true, message: '请选择活动场地', trigger: 'change' }],
  date: [{ required: true, message: '请选择日期', trigger: 'change' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
}

const renderedMarkdown = computed(() => marked.parse(form.description || ''))

async function doUpload(options) {
  try {
    const data = await api.uploadFile(options.file)
    form.cover = data.url
    ElMessage.success('封面上传成功')
  } catch (e) {
    // 已提示
  }
}

async function onTimeChange() {
  if (form.venue && form.date && form.start_time && form.end_time) {
    try {
      const res = await api.checkConflict({
        venue_id: form.venue, date: form.date,
        start_time: form.start_time, end_time: form.end_time,
        attendees: form.attendees,
        exclude_activity_id: isEdit.value ? Number(route.params.id) : null,
      })
      conflictChecked.value = true
      hasConflict.value = res.has_conflict
      conflicts.value = res.conflicts || []
      conflictDetails.value = res.conflict_details || []
    } catch (e) { /* ignore */ }
  }
}
function onVenueChange() { onTimeChange() }

function availableEquipment(row) {
  const selected = new Set(form.equipment_items.filter(i => i !== row).map(i => i.equipment))
  return equipmentList.value.filter(e => !selected.has(e.id))
}
function addEquipment() {
  const used = new Set(form.equipment_items.map(i => i.equipment))
  const first = equipmentList.value.find(e => !used.has(e.id))
  if (!first) return ElMessage.warning('已没有可添加的设备')
  form.equipment_items.push({ equipment: first.id, quantity: 1, rowId: null })
}
function removeEquipment(index) {
  form.equipment_items.splice(index, 1)
}

async function syncEquipment(activityId) {
  const selected = new Set()
  const errors = []
  for (const item of form.equipment_items) {
    if (!item.equipment) continue
    selected.add(item.equipment)
    try {
      if (item.rowId) {
        await api.updateActivityEquipment(item.rowId, { quantity: item.quantity })
      } else {
        await api.bindEquipment({ activity: activityId, equipment: item.equipment, quantity: item.quantity })
      }
    } catch (e) {
      errors.push(e?.response?.data?.message || '设备绑定失败')
    }
  }
  for (const [equipmentId, rowId] of Object.entries(originalEquipment.value)) {
    if (!selected.has(Number(equipmentId))) {
      try { await api.deleteActivityEquipment(rowId) } catch { /* 忽略已删除 */ }
    }
  }
  if (errors.length) {
    ElMessage.warning(`活动已保存，但部分设备未绑定：${errors[0]}`)
  }
}

function severityText(s) { return { ERROR: '严重冲突', WARNING: '提醒', INFO: '提示' }[s] || '提醒' }

function buildPayload() {
  return {
    name: form.name, type: form.type, attendees: form.attendees,
    cover: form.cover, description: form.description,
    venue: form.venue || null, date: form.date,
    start_time: form.start_time, end_time: form.end_time,
    contact_name: form.contact_name, contact_phone: form.contact_phone,
    credit_hours: form.credit_hours,
    registration_enabled: form.registration_enabled,
    registration_mode: form.registration_mode,
    registration_limit: form.registration_limit,
    registration_deadline: form.registration_deadline || null,
    waitlist_enabled: form.waitlist_enabled,
  }
}

async function save(submit) {
  await formRef.value.validate()
  saving.value = true
  const payload = buildPayload()
  let id = route.params.id
  if (isEdit.value && isChange.value) {
    await api.changeActivity(id, payload)
    ElMessage.success('活动变更已保存，已通知报名者')
    saving.value = false
    router.push(`/activities/${id}`)
    return
  }
  if (isEdit.value) {
    await api.updateActivity(id, payload)
    ElMessage.success('已更新')
  } else {
    const created = await api.createActivity(payload)
    id = created.id
    ElMessage.success('已保存')
  }
  await syncEquipment(id)
  if (submit) {
    const res = await api.submitActivity(id)
    if (res.has_conflict) {
      const count = (res.conflict_details || res.conflicts || []).length
      ElMessage.warning(`已提交，检测到 ${count} 条冲突，等待管理员审核`)
    } else {
      ElMessage.success('已提交审核')
    }
  }
  saving.value = false
  router.push('/activities')
}

onMounted(async () => {
  const [venueData, equipmentData] = await Promise.all([
    api.getVenues({ page_size: 100 }),
    api.getEquipment({ page_size: 100 }),
  ])
  venues.value = venueData.results || venueData
  equipmentList.value = equipmentData.results || equipmentData
  if (isEdit.value) {
    const [activity, aeData] = await Promise.all([
      api.getActivity(route.params.id),
      api.getActivityEquipment({ activity: route.params.id, page_size: 100 }),
    ])
    const rows = aeData.results || aeData
    form.equipment_items = rows.map(r => ({ equipment: r.equipment, quantity: r.quantity, rowId: r.id }))
    originalEquipment.value = Object.fromEntries(rows.map(r => [r.equipment, r.id]))
    Object.assign(form, {
      name: activity.name, type: activity.type, attendees: activity.attendees,
      cover: activity.cover || '', description: activity.description || '',
      venue: activity.venue, date: activity.date,
      start_time: activity.start_time, end_time: activity.end_time,
      contact_name: activity.contact_name, contact_phone: activity.contact_phone,
      credit_hours: Number(activity.credit_hours || 0),
      registration_enabled: activity.registration_enabled !== false,
      registration_mode: activity.registration_mode || 'AUTO',
      registration_limit: activity.registration_limit || 0,
      registration_deadline: activity.registration_deadline || null,
      waitlist_enabled: activity.waitlist_enabled !== false,
    })
  } else {
    const q = route.query
    if (q.venue) form.venue = Number(q.venue)
    if (q.date) form.date = q.date
    if (q.start) form.start_time = q.start
    if (q.end) form.end_time = q.end
    if (q.attendees) form.attendees = Math.max(1, Number(q.attendees))
  }
})
</script>

<style scoped>
.cover-preview {
  width: 120px;
  height: 80px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid #dcdfe6;
}
.markdown-preview {
  width: 100%;
  min-height: 150px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  padding: 12px;
  background: #fafafa;
}
.conflict-suggestion { color: #909399; font-size: 12px; }
.equip-editor { width: 100%; }
.equip-row { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }
.form-tip { width: 100%; color: #94a3b8; font-size: 12px; margin-top: 4px; }
.form-inline-tip { margin-left: 10px; color: #94a3b8; font-size: 12px; }
</style>
