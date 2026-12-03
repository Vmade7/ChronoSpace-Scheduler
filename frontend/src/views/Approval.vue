<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">审批管理</div>
    </div>

    <div class="toolbar">
      <el-input v-model="searchQuery" placeholder="搜索活动名称/组织者/场地" clearable style="width: 280px" @keyup.enter="loadAll" @clear="loadAll" />
      <el-button @click="loadAll"><el-icon><Search /></el-icon> 查询</el-button>
      <el-button @click="searchQuery = ''; loadAll()">重置</el-button>
    </div>

    <el-tabs v-model="activeTab">
      <el-tab-pane :label="`待审批 (${tabTotals.PENDING})`" name="PENDING" />
      <el-tab-pane :label="`已通过 (${tabTotals.APPROVED})`" name="APPROVED" />
      <el-tab-pane :label="`已驳回 (${tabTotals.REJECTED})`" name="REJECTED" />
    </el-tabs>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="活动名称" min-width="160" />
      <el-table-column prop="organizer_name" label="申请人" width="120" />
      <el-table-column prop="venue_name" label="场地" width="140" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="start_time" label="开始" width="92" />
      <el-table-column prop="end_time" label="结束" width="92" />
      <el-table-column prop="attendees" label="人数" width="70" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push({ path: `/activities/${row.id}`, query: { from: 'approval' } })">详情</el-button>
          <template v-if="row.status === 'PENDING'">
            <el-button size="small" type="primary" @click="openApproval(row)">审批</el-button>
            <el-button size="small" type="danger" @click="doReject(row)">驳回</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <!-- 审批弹窗：冲突详情 + 裁决 + 审批 -->
    <el-dialog v-model="approvalVisible" :title="`审批：${approvalTarget?.name || ''}`" width="660px">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="申请人">{{ approvalTarget?.organizer_name }}</el-descriptions-item>
        <el-descriptions-item label="场地">{{ approvalTarget?.venue_name || '未指定' }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ approvalTarget?.date }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ approvalTarget?.start_time }} - {{ approvalTarget?.end_time }}</el-descriptions-item>
        <el-descriptions-item label="人数">{{ approvalTarget?.attendees }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ typeMap[approvalTarget?.type] || approvalTarget?.type }}</el-descriptions-item>
      </el-descriptions>

      <el-divider content-position="left">冲突检测</el-divider>
      <el-alert v-if="hasPendingCompetition" type="warning" :closable="false" show-icon style="margin-bottom: 8px">
        存在更早的待审批申请，请先处理或驳回该申请，不能强制通过。
      </el-alert>
      <div v-if="conflicts.length === 0" class="no-conflict">未检测到冲突</div>
      <div v-for="(c, i) in conflicts" :key="i" class="conflict-item">
        <div class="conflict-head">
          <el-tag :type="c.severity === 'ERROR' ? 'danger' : 'warning'" size="small">{{ severityText(c.severity) }}</el-tag>
          <span class="conflict-type">{{ typeLabel(c.type) }}</span>
          <el-tag v-if="c.resolved" type="success" size="small">已裁决</el-tag>
        </div>
        <div class="conflict-msg">{{ c.message }}</div>
        <div v-if="c.suggestion" class="conflict-suggestion">建议：{{ c.suggestion }}</div>
        <div v-if="c.log_id && !c.resolved" class="conflict-actions">
          <el-button size="small" type="success" @click="resolveConflict(c, 'ALLOWED')">允许</el-button>
          <el-button size="small" type="danger" @click="resolveConflict(c, 'REJECTED')">拒绝</el-button>
        </div>
      </div>

      <el-divider content-position="left">审批意见</el-divider>
      <el-input v-model="approvalRemark" type="textarea" :rows="2" placeholder="审批意见（驳回时必填）" />

      <template #footer>
        <el-button @click="approvalVisible = false">关闭</el-button>
        <el-button type="danger" @click="doApproveReject">驳回</el-button>
        <el-button v-if="hasBlocking && !hasPendingCompetition" type="warning" @click="doOverride">强制通过</el-button>
        <el-button type="success" @click="doApprove">通过</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as api from '../api'
import { showConflictError } from '../utils/conflict'

const activeTab = ref('PENDING')
const searchQuery = ref('')
const TABS = ['PENDING', 'APPROVED', 'REJECTED']
const tabRows = reactive({ PENDING: [], APPROVED: [], REJECTED: [] })
const tabTotals = reactive({ PENDING: 0, APPROVED: 0, REJECTED: 0 })
const rows = computed(() => tabRows[activeTab.value] || [])
const loading = ref(false)

const typeMap = {
  LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演',
  MEETING: '会议', OTHER: '其他',
}
const conflictTypeMap = {
  VENUE_OVERLAP: '场地时间重叠',
  EQUIPMENT_SHORTAGE: '设备不足',
  CAPACITY_EXCEEDED: '人数超容量',
  VENUE_MAINTENANCE: '场地维护中',
  ORGANIZER_OVERLAP: '组织者时段冲突',
}
function typeLabel(t) { return conflictTypeMap[t] || t || '冲突' }
function severityText(s) { return { ERROR: '严重冲突', WARNING: '提醒', INFO: '提示' }[s] || '提醒' }

const approvalVisible = ref(false)
const approvalTarget = ref(null)
const approvalRemark = ref('')
const conflicts = ref([])
const hasBlocking = computed(() => conflicts.value.some(c => c.severity === 'ERROR' && !c.resolved))
const hasPendingCompetition = computed(() => conflicts.value.some(c => c.code === 'PENDING_COMPETITION'))

async function loadAll() {
  loading.value = true
  try {
    const results = await Promise.all(TABS.map(status =>
      api.getActivities({ status, search: searchQuery.value || undefined, page: 1, page_size: 100 })
    ))
    TABS.forEach((status, index) => {
      const data = results[index]
      tabRows[status] = data.results || []
      tabTotals[status] = data.count || tabRows[status].length
    })
  } finally {
    loading.value = false
  }
}

async function refreshConflicts(id) {
  try {
    const res = await api.getActivityConflicts(id)
    conflicts.value = res.conflicts || []
  } catch (e) { /* ignore */ }
}

async function openApproval(row) {
  approvalTarget.value = row
  approvalRemark.value = ''
  conflicts.value = []
  approvalVisible.value = true
  await refreshConflicts(row.id)
}

async function resolveConflict(c, result) {
  let reason = ''
  if (result === 'REJECTED') {
    const { value } = await ElMessageBox.prompt('请输入拒绝原因（拒绝后将同时驳回该活动）', '拒绝冲突', { inputType: 'textarea' })
    reason = value
  } else {
    try {
      await ElMessageBox.confirm('确认允许该冲突？允许后该冲突不再阻断审批。', '允许冲突', { type: 'warning' })
    } catch {
      return
    }
  }
  await api.resolveConflict(c.log_id, { resolution_result: result, reason })
  ElMessage.success('已裁决')
  await refreshConflicts(approvalTarget.value.id)
  await loadAll()
}

async function doApprove() {
  try {
    await api.approveActivity(approvalTarget.value.id, approvalRemark.value)
    ElMessage.success('已通过')
    approvalVisible.value = false
    loadAll()
  } catch (e) {
    await showConflictError(e)
    await refreshConflicts(approvalTarget.value.id)
  }
}

async function doApproveReject() {
  if (!approvalRemark.value) return ElMessage.warning('请填写驳回原因')
  await api.rejectActivity(approvalTarget.value.id, approvalRemark.value)
  ElMessage.success('已驳回')
  approvalVisible.value = false
  loadAll()
}

async function doOverride() {
  const { value } = await ElMessageBox.prompt('请输入强制通过理由（必填）', '强制通过', {
    inputType: 'textarea',
    inputValidator: (v) => (v && v.trim() ? true : '理由不能为空'),
  })
  await api.overrideActivity(approvalTarget.value.id, value)
  ElMessage.success('已强制通过')
  approvalVisible.value = false
  loadAll()
}

// 快捷驳回（表格行内）
async function doReject(row) {
  const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { inputType: 'textarea' })
  await api.rejectActivity(row.id, value)
  ElMessage.success('已驳回')
  loadAll()
}

onMounted(loadAll)
</script>

<style scoped>
.no-conflict { color: #67c23a; font-size: 13px; padding: 4px 0; }
.conflict-item { padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
.conflict-head { display: flex; align-items: center; gap: 8px; }
.conflict-type { font-weight: 600; font-size: 13px; }
.conflict-msg { margin-top: 4px; font-size: 13px; color: #606266; }
.conflict-suggestion { margin-top: 2px; font-size: 12px; color: #909399; }
.conflict-actions { margin-top: 6px; }
</style>
