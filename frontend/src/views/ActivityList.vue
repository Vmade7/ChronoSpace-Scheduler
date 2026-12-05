<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">我的活动</div>
      <el-button type="primary" @click="$router.push('/activities/create')">
        <el-icon><Plus /></el-icon> 发布新活动
      </el-button>
    </div>

    <!-- 搜索 / 筛选 / 排序 -->
    <div class="toolbar">
      <el-input v-model="query.search" placeholder="搜索活动名称/联系人" clearable style="width: 220px" @keyup.enter="reload" @clear="reload" />
      <el-select v-model="query.status" placeholder="状态" clearable style="width: 140px" @change="reload">
        <el-option v-for="(t, k) in statusMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-select v-model="query.type" placeholder="类型" clearable style="width: 140px" @change="reload">
        <el-option v-for="(t, k) in typeMap" :key="k" :label="t" :value="k" />
      </el-select>
      <el-select v-model="query.ordering" placeholder="排序" clearable style="width: 160px" @change="reload">
        <el-option label="日期升序" value="date" />
        <el-option label="日期降序" value="-date" />
        <el-option label="人数降序" value="-attendees" />
      </el-select>
      <el-button @click="reload"><el-icon><Search /></el-icon> 查询</el-button>
      <el-button @click="reset">重置</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="活动名称" min-width="160" />
      <el-table-column prop="venue_name" label="场地" width="130" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="start_time" label="开始" width="92" />
      <el-table-column prop="end_time" label="结束" width="92" />
      <el-table-column prop="attendees" label="人数" width="70" />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">{{ typeMap[row.type] || row.type }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ statusMap[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/activities/${row.id}`)">查看</el-button>
          <el-button v-if="['DRAFT','PENDING','REJECTED'].includes(row.status)" size="small" type="primary" plain @click="$router.push(`/activities/${row.id}/edit`)">编辑</el-button>
          <el-button v-if="['DRAFT','REJECTED'].includes(row.status)" size="small" type="success" @click="doSubmit(row)">提交</el-button>
          <el-button v-if="row.status === 'PENDING'" size="small" type="warning" @click="doWithdraw(row)">撤回</el-button>
          <el-button v-if="isAdmin && row.status === 'PENDING'" size="small" type="primary" @click="openApproval(row)">审批</el-button>
          <el-button v-if="['APPROVED','IN_PROGRESS'].includes(row.status)" size="small" plain @click="$router.push(`/activities/${row.id}/registrations`)">报名管理</el-button>
          <el-button v-if="['DRAFT','PENDING','APPROVED'].includes(row.status)" size="small" type="danger" @click="doCancel(row)">取消</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        layout="total, prev, pager, next, sizes"
        :page-sizes="[10, 20, 50]"
        @current-change="load"
        @size-change="reload"
      />
    </div>

    <!-- 审批弹窗 -->
    <el-dialog v-model="approvalVisible" title="审批活动" width="480px">
      <p><b>活动：</b>{{ approvalTarget?.name }}</p>
      <el-input v-model="approvalRemark" type="textarea" :rows="3" placeholder="审批意见（驳回时必填）" />
      <template #footer>
        <el-button @click="approvalVisible = false">取消</el-button>
        <el-button type="danger" @click="doReject">驳回</el-button>
        <el-button type="success" @click="doApprove">通过</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'
import { showConflictError } from '../utils/conflict'

const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)

const rows = ref([])
const total = ref(0)
const loading = ref(false)
const query = reactive({ search: '', status: '', type: '', ordering: '', page: 1, page_size: 10 })

const statusMap = {
  DRAFT: '草稿', PENDING: '待审批', APPROVED: '已通过', REJECTED: '已驳回',
  IN_PROGRESS: '进行中', ENDED: '已结束', CANCELLED: '已取消', WITHDRAWN: '已撤回',
}
const typeMap = {
  LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演',
  MEETING: '会议', OTHER: '其他',
}
function statusType(s) {
  return { PENDING: 'warning', APPROVED: 'success', IN_PROGRESS: 'primary', REJECTED: 'danger', CANCELLED: 'info', WITHDRAWN: 'info', DRAFT: 'info', ENDED: 'info' }[s] || 'info'
}

const approvalVisible = ref(false)
const approvalTarget = ref(null)
const approvalRemark = ref('')

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, page_size: query.page_size }
    if (query.search) params.search = query.search
    if (query.status) params.status = query.status
    if (query.type) params.type = query.type
    if (query.ordering) params.ordering = query.ordering
    const data = await api.getActivities(params)
    rows.value = data.results
    total.value = data.count
  } finally {
    loading.value = false
  }
}

function reload() {
  query.page = 1
  load()
}
function reset() {
  Object.assign(query, { search: '', status: '', type: '', ordering: '', page: 1, page_size: 10 })
  load()
}

async function doSubmit(row) {
  await ElMessageBox.confirm('确认提交审核？提交后将进行冲突检测。', '提示', { type: 'warning' })
  const res = await api.submitActivity(row.id)
  if (res.has_conflict) {
    const count = (res.conflict_details || res.conflicts || []).length
    ElMessage.warning(`已提交，但检测到 ${count} 条冲突，等待管理员裁决`)
  } else {
    ElMessage.success(res.message || '提交成功')
  }
  load()
}
async function doWithdraw(row) {
  await ElMessageBox.confirm('确认撤回该活动？', '提示', { type: 'warning' })
  await api.withdrawActivity(row.id)
  ElMessage.success('已撤回')
  load()
}
async function doCancel(row) {
  await ElMessageBox.confirm('确认取消该活动？', '提示', { type: 'warning' })
  await api.cancelActivity(row.id)
  ElMessage.success('已取消')
  load()
}
function openApproval(row) {
  approvalTarget.value = row
  approvalRemark.value = ''
  approvalVisible.value = true
}
async function doApprove() {
  try {
    await api.approveActivity(approvalTarget.value.id, approvalRemark.value)
    ElMessage.success('已通过')
    approvalVisible.value = false
    load()
  } catch (e) {
    await showConflictError(e)
  }
}
async function doReject() {
  if (!approvalRemark.value) return ElMessage.warning('请填写驳回原因')
  await api.rejectActivity(approvalTarget.value.id, approvalRemark.value)
  ElMessage.success('已驳回')
  approvalVisible.value = false
  load()
}

onMounted(load)
</script>

<style scoped>
:deep(.el-table .cell) { white-space: nowrap; }
</style>
