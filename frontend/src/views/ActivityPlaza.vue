<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <div class="page-title">活动广场</div>
        <div class="page-subtitle">浏览已通过的活动，报名后可在“我的报名”中取消或签到</div>
      </div>
    </div>

    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索活动名称/场地" clearable style="width: 240px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.type" placeholder="活动类型" clearable style="width: 150px" @change="reload">
        <el-option v-for="(t, k) in typeMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-button @click="reload"><el-icon><Search /></el-icon> 查询</el-button>
    </div>

    <el-empty v-if="!loading && rows.length === 0" description="暂无可报名活动" />
    <el-row :gutter="16" v-loading="loading">
      <el-col :xs="24" :sm="12" :md="8" v-for="a in rows" :key="a.id">
        <el-card class="activity-card" shadow="hover">
          <div class="card-head">
            <el-tag size="small" type="success">{{ statusText(a.status) }}</el-tag>
            <span class="type">{{ typeMap[a.type] || a.type }}</span>
          </div>
          <h3>{{ a.name }}</h3>
          <div class="meta">
            <div><el-icon><Location /></el-icon> {{ a.venue_name || '未指定场地' }}</div>
            <div><el-icon><Calendar /></el-icon> {{ a.date }} {{ a.start_time }} - {{ a.end_time }}</div>
            <div><el-icon><User /></el-icon> {{ a.registration_count }} / {{ a.attendees || '不限' }} 人</div>
          </div>
          <div class="card-actions">
            <el-button size="small" @click="$router.push(`/activities/${a.id}`)">详情</el-button>
            <el-button
              v-if="!a.is_registered"
              size="small"
              type="primary"
              :disabled="isFull(a) || a.status !== 'APPROVED'"
              @click="onRegister(a)"
            >
              {{ isFull(a) ? '已满' : '报名' }}
            </el-button>
            <el-button v-else size="small" type="warning" plain @click="onCancel(a)">取消报名</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="pagination-wrap">
      <el-pagination v-model:current-page="query.page" v-model:page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="load" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'

const rows = ref([])
const total = ref(0)
const loading = ref(false)
const query = reactive({ search: '', type: '', page: 1, page_size: 12 })
const typeMap = {
  LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演',
  MEETING: '会议', OTHER: '其他',
}

function statusText(s) {
  return { APPROVED: '报名中', IN_PROGRESS: '进行中', ENDED: '已结束' }[s] || s
}
function isFull(a) {
  return !!a.attendees && a.registration_count >= a.attendees
}

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.type) params.type = query.type
    const data = await api.getPublicActivities(params)
    rows.value = data.results || data
    total.value = data.count || rows.value.length
  } finally {
    loading.value = false
  }
}
function reload() { query.page = 1; load() }

async function onRegister(a) {
  try {
    await api.registerActivity(a.id)
    ElMessage.success('报名成功')
    load()
  } catch (e) {
    // 错误已由拦截器提示
  }
}
async function onCancel(a) {
  try {
    await ElMessageBox.confirm(`确认取消报名「${a.name}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  await api.cancelRegistration(a.id)
  ElMessage.success('已取消报名')
  load()
}

onMounted(load)
</script>

<style scoped>
.activity-card { margin-bottom: 16px; height: calc(100% - 16px); }
.card-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.type { font-size: 12px; color: #94a3b8; }
.activity-card h3 { font-size: 17px; margin-bottom: 10px; color: #0f172a; }
.meta { display: flex; flex-direction: column; gap: 6px; color: #64748b; font-size: 13px; }
.meta .el-icon { vertical-align: -2px; margin-right: 4px; }
.card-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
</style>
