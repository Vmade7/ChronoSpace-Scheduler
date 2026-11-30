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
              · [{{ c.severity }}] {{ c.message }}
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
      <el-form-item label="优先级">
        <el-input-number v-model="form.priority" :min="0" />
      </el-form-item>

      <el-form-item>
        <el-button type="info" @click="save(false)">保存草稿</el-button>
        <el-button type="primary" @click="save(true)">提交审核</el-button>
        <el-button @click="$router.back()">取消</el-button>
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

const formRef = ref()
const venues = ref([])
const editorMode = ref('edit')
const conflictChecked = ref(false)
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
  contact_name: '', contact_phone: '', credit_hours: 0, priority: 0,
})

const rules = {
  name: [{ required: true, message: '请输入活动名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  attendees: [{ required: true, message: '请输入参与人数', trigger: 'blur' }],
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

function buildPayload() {
  return {
    name: form.name, type: form.type, attendees: form.attendees,
    cover: form.cover, description: form.description,
    venue: form.venue || null, date: form.date,
    start_time: form.start_time, end_time: form.end_time,
    contact_name: form.contact_name, contact_phone: form.contact_phone,
    credit_hours: form.credit_hours, priority: form.priority,
  }
}

async function save(submit) {
  await formRef.value.validate()
  const payload = buildPayload()
  let id = route.params.id
  if (isEdit.value) {
    await api.updateActivity(id, payload)
    ElMessage.success('已更新')
  } else {
    const created = await api.createActivity(payload)
    id = created.id
    ElMessage.success('已保存')
  }
  if (submit) {
    const res = await api.submitActivity(id)
    if (res.has_conflict) {
      const count = (res.conflict_details || res.conflicts || []).length
      ElMessage.warning(`已提交，检测到 ${count} 条冲突，等待管理员审核`)
    } else {
      ElMessage.success('已提交审核')
    }
  }
  router.push('/activities')
}

onMounted(async () => {
  const data = await api.getVenues({ page_size: 100 })
  venues.value = data.results || data
  if (isEdit.value) {
    const activity = await api.getActivity(route.params.id)
    Object.assign(form, {
      name: activity.name, type: activity.type, attendees: activity.attendees,
      cover: activity.cover || '', description: activity.description || '',
      venue: activity.venue, date: activity.date,
      start_time: activity.start_time, end_time: activity.end_time,
      contact_name: activity.contact_name, contact_phone: activity.contact_phone,
      credit_hours: Number(activity.credit_hours || 0), priority: activity.priority,
    })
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
</style>
