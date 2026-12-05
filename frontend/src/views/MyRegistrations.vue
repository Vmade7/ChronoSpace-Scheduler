<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <div class="page-title">我的报名</div>
        <div class="page-subtitle">查看报名状态、报名凭证，并管理自己的报名</div>
      </div>
      <el-button plain @click="$router.push('/plaza')">去活动广场</el-button>
    </div>

    <el-row :gutter="14" class="stat-row">
      <el-col :span="6"><div class="stat-pill"><b>{{ counts.total }}</b><span>全部报名</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ counts.approved }}</b><span>已通过</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ counts.waitlist }}</b><span>候补中</span></div></el-col>
      <el-col :span="6"><div class="stat-pill"><b>{{ counts.checked }}</b><span>已核销</span></div></el-col>
    </el-row>

    <div class="toolbar">
      <el-radio-group v-model="status" @change="load">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="PENDING">待审核</el-radio-button>
        <el-radio-button value="APPROVED">已通过</el-radio-button>
        <el-radio-button value="WAITLIST">候补</el-radio-button>
        <el-radio-button value="CHECKED_IN">已核销</el-radio-button>
      </el-radio-group>
    </div>

    <el-table :data="rows" v-loading="loading" border>
      <el-table-column label="活动" min-width="220">
        <template #default="{ row }">
          <div class="activity-name" @click="$router.push(`/activities/${row.activity}`)">{{ row.activity_name }}</div>
          <div class="activity-meta">{{ row.activity_date }} {{ row.activity_start_time }}–{{ row.activity_end_time }}</div>
        </template>
      </el-table-column>
      <el-table-column prop="venue_name" label="场地" width="150" />
      <el-table-column label="报名状态" width="110">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="ticket_code" label="报名凭证" width="170" />
      <el-table-column prop="created_at" label="报名时间" width="170" />
      <el-table-column label="操作" width="210" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" plain @click="openTicket(row)">凭证二维码</el-button>
          <el-button
            v-if="!['CANCELLED','REJECTED','CHECKED_IN'].includes(row.status)"
            size="small"
            type="danger"
            plain
            @click="onCancel(row)"
          >取消报名</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div v-if="!loading && rows.length === 0" class="empty">
      还没有报名记录，去活动广场看看有什么活动吧。
    </div>

    <TicketQrDialog v-model="ticketVisible" :registration="ticketTarget" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import TicketQrDialog from '../components/TicketQrDialog.vue'
import * as api from '../api'

const rows = ref([])
const counts = reactive({ total: 0, approved: 0, waitlist: 0, checked: 0 })
const status = ref('')
const loading = ref(false)
const ticketVisible = ref(false)
const ticketTarget = ref(null)

function statusType(s) {
  return { PENDING: 'warning', APPROVED: 'success', WAITLIST: 'warning', CHECKED_IN: 'success', REJECTED: 'danger', CANCELLED: 'info' }[s] || 'info'
}

async function load() {
  loading.value = true
  try {
    const data = await api.getMyRegistrations(status.value ? { status: status.value } : {})
    rows.value = data.results || []
    Object.assign(counts, data.counts || {})
  } finally {
    loading.value = false
  }
}

function openTicket(row) {
  ticketTarget.value = row
  ticketVisible.value = true
}

async function onCancel(row) {
  await ElMessageBox.confirm(`确认取消「${row.activity_name}」的报名？`, '取消报名', { type: 'warning' })
  await api.cancelRegistration(row.id)
  ElMessage.success('已取消报名')
  load()
}

onMounted(load)
</script>

<style scoped>
.page-subtitle { color: #8a96a8; font-size: 12px; margin-top: 6px; }
.stat-row { margin-bottom: 16px; }
.stat-pill { background: #fbf8f1; border: 1px solid #eee6d7; border-radius: 12px; padding: 14px 16px; display: flex; align-items: baseline; gap: 8px; }
.stat-pill b { font-size: 24px; color: #d97706; }
.stat-pill span { color: #8a96a8; font-size: 12px; }
.toolbar { margin-bottom: 14px; }
.activity-name { font-weight: 600; color: #0f1b2d; cursor: pointer; }
.activity-name:hover { color: #d97706; }
.activity-meta { font-size: 12px; color: #8a96a8; margin-top: 4px; }
.empty { text-align: center; color: #94a3b8; font-size: 13px; padding: 26px 0; }
</style>
