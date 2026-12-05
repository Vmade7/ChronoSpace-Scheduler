<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <el-button link @click="$router.push(`/activities/${route.params.id}`)">← 返回活动详情</el-button>
        <div class="page-title">报名管理</div>
        <p v-if="activity" class="sub-title">{{ activity.name }} · {{ activity.date }} {{ activity.start_time }}-{{ activity.end_time }}</p>
      </div>
      <div class="header-actions">
        <el-button plain @click="exportList">导出名单</el-button>
        <el-button type="primary" @click="copyShare">复制报名链接</el-button>
      </div>
    </div>

    <el-row :gutter="14" class="stat-row">
      <el-col :span="6"><div class="stat-pill"><b>{{ stats.total }}</b><span>全部报名</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ stats.approved }}</b><span>已通过</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ stats.waitlist }}</b><span>候补中</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ stats.checked }}</b><span>已核销</span></div></el-col>
    </el-row>

    <div class="toolbar">
      <el-radio-group v-model="status" @change="load">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="PENDING">待审核</el-radio-button>
        <el-radio-button value="APPROVED">已通过</el-radio-button>
        <el-radio-button value="WAITLIST">候补</el-radio-button>
        <el-radio-button value="CHECKED_IN">已核销</el-radio-button>
      </el-radio-group>
      <div class="checkin-box">
        <el-input v-model="ticketCode" placeholder="输入报名凭证核销" clearable style="width: 220px" @keyup.enter="checkInByCode" />
        <el-button type="success" plain :loading="checking" @click="checkInByCode">核销</el-button>
        <el-button plain @click="scanVisible = true">扫码核销</el-button>
      </div>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column prop="name" label="姓名" width="110" />
      <el-table-column prop="identifier" label="学号/工号" min-width="130" />
      <el-table-column prop="phone" label="手机号" width="130" />
      <el-table-column prop="email" label="邮箱" min-width="180" show-overflow-tooltip />
      <el-table-column prop="remark" label="备注" min-width="140" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="报名时间" width="170" />
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button v-if="['PENDING','WAITLIST'].includes(row.status)" size="small" type="success" @click="onApprove(row)">通过</el-button>
          <el-button v-if="['PENDING','WAITLIST'].includes(row.status)" size="small" type="danger" plain @click="onReject(row)">拒绝</el-button>
          <el-button v-if="['PENDING','APPROVED'].includes(row.status)" size="small" type="primary" plain @click="onCheckIn(row)">核销</el-button>
          <el-button v-if="!['CANCELLED','REJECTED'].includes(row.status)" size="small" link type="danger" @click="onCancel(row)">取消</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div v-if="!loading && rows.length === 0" class="empty">还没有报名记录，分享报名二维码后即可开始收集。</div>

    <QrScanDialog v-model="scanVisible" @scan="onScan" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import QrScanDialog from '../components/QrScanDialog.vue'
import * as api from '../api'

const route = useRoute()
const activity = ref(null)
const rows = ref([])
const status = ref('')
const loading = ref(false)
const checking = ref(false)
const ticketCode = ref('')
const scanVisible = ref(false)

const stats = computed(() => ({
  total: rows.value.length,
  approved: rows.value.filter(r => r.status === 'APPROVED' || r.status === 'CHECKED_IN').length,
  waitlist: rows.value.filter(r => r.status === 'WAITLIST').length,
  checked: rows.value.filter(r => r.status === 'CHECKED_IN').length,
}))

function statusType(s) {
  return { PENDING: 'warning', APPROVED: 'success', WAITLIST: 'warning', CHECKED_IN: 'success', REJECTED: 'danger', CANCELLED: 'info' }[s] || 'info'
}

async function load() {
  loading.value = true
  try {
    const data = await api.getActivityRegistrations(route.params.id, status.value ? { status: status.value } : {})
    activity.value = data.activity
    rows.value = data.results || []
  } finally {
    loading.value = false
  }
}

async function onApprove(row) {
  await api.approveRegistration(row.id)
  ElMessage.success('已通过报名')
  load()
}

async function onReject(row) {
  const { value } = await ElMessageBox.prompt('请输入拒绝原因', '拒绝报名', {
    inputType: 'textarea', inputPlaceholder: '可选',
  })
  await api.rejectRegistration(row.id, value || '')
  ElMessage.success('已拒绝报名')
  load()
}

async function onCancel(row) {
  await ElMessageBox.confirm(`确认取消 ${row.name} 的报名？`, '取消报名', { type: 'warning' })
  await api.cancelRegistration(row.id)
  ElMessage.success('已取消报名')
  load()
}

async function onCheckIn(row) {
  await ElMessageBox.confirm(`确认 ${row.name} 已到场？`, '现场核销', { type: 'warning' })
  await api.checkInRegistration(row.id)
  ElMessage.success('核销成功')
  load()
}

async function onScan(code) {
  ticketCode.value = String(code || '').trim()
  if (ticketCode.value) await checkInByCode()
}

async function checkInByCode() {
  if (!ticketCode.value.trim()) return ElMessage.warning('请输入报名凭证')
  checking.value = true
  try {
    await api.checkInByCode(route.params.id, ticketCode.value.trim())
    ElMessage.success('核销成功')
    ticketCode.value = ''
    load()
  } finally {
    checking.value = false
  }
}

function copyShare() {
  if (!activity.value?.share_code) return ElMessage.warning('分享码未生成')
  const url = `${window.location.origin}/r/${activity.value.share_code}`
  navigator.clipboard?.writeText(url).then(
    () => ElMessage.success('报名链接已复制'),
    () => ElMessage.warning('复制失败，请手动复制'),
  )
}

async function exportList() {
  const response = await api.exportRegistrations(route.params.id)
  const blob = new Blob([response.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `报名名单_${activity.value?.name || route.params.id}.xlsx`
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(load)
</script>

<style scoped>
.sub-title { margin: 6px 0 0; font-size: 12px; color: #8a96a8; }
.header-actions { display: flex; gap: 8px; }
.stat-row { margin-bottom: 16px; }
.stat-pill { background: #fbf8f1; border: 1px solid #eee6d7; border-radius: 12px; padding: 14px 16px; display: flex; align-items: baseline; gap: 8px; }
.stat-pill b { font-size: 24px; color: #d97706; }
.stat-pill span { color: #8a96a8; font-size: 12px; }
.toolbar { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.checkin-box { display: flex; gap: 8px; }
.empty { text-align: center; color: #94a3b8; font-size: 13px; padding: 26px 0; }
</style>
