<template>
  <div v-if="activity">
    <el-row :gutter="16">
      <el-col :span="16">
        <el-card shadow="never" class="mb">
          <template #header>
            <div class="detail-header">
              <span class="detail-title">{{ activity.name }}</span>
              <el-tag :type="statusType(activity.status)">{{ statusMap[activity.status] }}</el-tag>
            </div>
          </template>

          <img v-if="activity.cover" :src="activity.cover" class="detail-cover" />
          <div class="markdown-body" v-html="renderedDesc"></div>

          <el-descriptions :column="2" border style="margin-top: 16px">
            <el-descriptions-item label="类型">{{ typeMap[activity.type] }}</el-descriptions-item>
            <el-descriptions-item label="场地">{{ activity.venue_name || '未指定' }}</el-descriptions-item>
            <el-descriptions-item label="日期">{{ activity.date }}</el-descriptions-item>
            <el-descriptions-item label="时间">{{ activity.start_time }} - {{ activity.end_time }}</el-descriptions-item>
            <el-descriptions-item label="参与人数">{{ activity.attendees }}</el-descriptions-item>
            <el-descriptions-item label="组织者">{{ activity.organizer_name }}</el-descriptions-item>
            <el-descriptions-item label="学分时长">{{ activity.credit_hours }}</el-descriptions-item>
            <el-descriptions-item label="报名情况">
              {{ activity.registration_count }} / {{ activity.registration_limit || activity.attendees }} 人
              <el-tag v-if="activity.registration_open" size="small" type="success" style="margin-left: 6px">报名中</el-tag>
              <el-tag v-else size="small" type="info" style="margin-left: 6px">未开放</el-tag>
            </el-descriptions-item>
          </el-descriptions>

          <el-alert
            v-if="canManageRegistrations"
            type="info"
            :closable="false"
            show-icon
            class="registration-tip"
          >
            <template #title>
              已报名 {{ activity.registration_count }} 人，剩余 {{ activity.remaining_slots ?? '不限' }} 个名额
            </template>
            <div class="registration-links">
              <el-button size="small" type="primary" plain @click="shareVisible = true">分享报名二维码</el-button>
              <el-button size="small" @click="$router.push(`/activities/${activity.id}/registrations`)">管理报名名单</el-button>
            </div>
          </el-alert>

          <div class="action-bar">
            <el-button
              v-if="canManageRegistrations && ['APPROVED','IN_PROGRESS'].includes(activity.status)"
              type="primary"
              plain
              @click="shareVisible = true"
            >分享报名</el-button>
            <el-button
              v-if="canManageRegistrations"
              plain
              @click="$router.push(`/activities/${activity.id}/registrations`)"
            >报名名单</el-button>
            <template v-if="isApprovalMode && isAdmin && activity.status === 'PENDING'">
              <el-button type="primary" @click="doAction('approve')">通过</el-button>
              <el-button type="danger" plain @click="doAction('reject')">驳回</el-button>
            </template>
            <template v-else>
              <el-button v-if="['DRAFT','REJECTED'].includes(activity.status) && isOwner" type="success" @click="doAction('submit')">提交审核</el-button>
              <el-button v-if="activity.status === 'PENDING' && isOwner" type="warning" @click="doAction('withdraw')">撤回</el-button>
              <el-button v-if="['APPROVED','IN_PROGRESS'].includes(activity.status) && (isOwner || isAdmin)" plain @click="$router.push(`/activities/${activity.id}/edit?change=1`)">变更活动</el-button>
              <el-button v-if="['DRAFT','PENDING','APPROVED'].includes(activity.status) && (isOwner || isAdmin)" type="danger" @click="doAction('cancel')">取消</el-button>
              <template v-if="isAdmin">
                <el-button v-if="activity.status === 'PENDING'" type="primary" @click="doAction('approve')">通过</el-button>
                <el-button v-if="activity.status === 'PENDING'" type="danger" plain @click="doAction('reject')">驳回</el-button>
              </template>
            </template>
          </div>
        </el-card>

      </el-col>

      <el-col :span="8">
        <!-- 状态流转历史 -->
        <el-card shadow="never" class="mb">
          <template #header>状态流转记录</template>
          <el-timeline>
            <el-timeline-item v-for="h in stateLog" :key="h.id" :timestamp="h.created_at">
              {{ h.from_status || '开始' }} → {{ h.to_status }}（{{ h.operator }}）
              <div v-if="h.remark" class="remark">{{ h.remark }}</div>
            </el-timeline-item>
          </el-timeline>
        </el-card>

        <!-- 资源捆绑 -->
        <el-card shadow="never">
          <template #header>关联设备</template>
          <div v-if="activityEquipment.length === 0" class="empty">暂无关联设备</div>
          <div v-for="ae in activityEquipment" :key="ae.id" class="equip-item">
            <span>{{ ae.equipment_name }} × {{ ae.quantity }}</span>
            <el-tag size="small">{{ aeStatus(ae.status) }}</el-tag>
            <div v-if="isAdmin">
              <el-button v-if="ae.status === 'PENDING'" size="small" @click="onConfirmEquipment(ae)">出库</el-button>
              <el-button v-if="ae.status === 'CONFIRMED'" size="small" @click="onReturnEquipment(ae)">归还</el-button>
            </div>
          </div>
          <el-divider />
          <div v-if="isAdmin" class="bind-row">
            <el-select v-model="bindEquipId" placeholder="设备" size="small" style="flex: 1">
              <el-option v-for="e in equipmentList" :key="e.id" :label="`${e.name}（余${e.available_count}）`" :value="e.id" />
            </el-select>
            <el-input-number v-model="bindQuantity" :min="1" size="small" style="width: 80px" />
            <el-button size="small" type="primary" @click="onBind">绑定</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <ActivityShareDialog v-model="shareVisible" :activity="activity" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'
import { showConflictError } from '../utils/conflict'
import ActivityShareDialog from '../components/ActivityShareDialog.vue'

const route = useRoute()
const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)
const shareVisible = ref(false)

const activity = ref(null)
const stateLog = ref([])
const activityEquipment = ref([])
const equipmentList = ref([])
const bindEquipId = ref(null)
const bindQuantity = ref(1)

const statusMap = {
  DRAFT: '草稿', PENDING: '待审批', APPROVED: '已通过', REJECTED: '已驳回',
  IN_PROGRESS: '进行中', ENDED: '已结束', CANCELLED: '已取消', WITHDRAWN: '已撤回',
}
const typeMap = {
  LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演',
  MEETING: '会议', OTHER: '其他',
}
const aeStatusMap = { PENDING: '待出库', CONFIRMED: '已出库', RETURNED: '已归还' }
function statusType(s) {
  return { PENDING: 'warning', APPROVED: 'success', IN_PROGRESS: 'primary', REJECTED: 'danger', CANCELLED: 'info', WITHDRAWN: 'info', DRAFT: 'info', ENDED: 'info' }[s] || 'info'
}
function aeStatus(s) { return aeStatusMap[s] || s }

const isOwner = computed(() => activity.value?.organizer === auth.user?.id)
const canManageRegistrations = computed(() => isAdmin.value || isOwner.value)
const isApprovalMode = computed(() => route.query.from === 'approval')
const renderedDesc = computed(() => marked.parse(activity.value?.description || '暂无描述'))

async function load() {
  const id = route.params.id
  const [act, log, aeData] = await Promise.all([
    api.getActivity(id),
    api.getStateLog(id),
    api.getActivityEquipment({ activity: id }),
  ])
  activity.value = act
  stateLog.value = log
  activityEquipment.value = aeData.results || aeData

  if (isAdmin.value) {
    const eq = await api.getEquipment({ page_size: 100 })
    equipmentList.value = eq.results || eq
  }
}

async function doAction(action) {
  const remark = ['approve', 'reject'].includes(action) ? '' : undefined
  if (action === 'reject') {
    const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { inputType: 'textarea' })
    await api.rejectActivity(activity.value.id, value)
  } else if (action === 'approve') {
    try {
      await api.approveActivity(activity.value.id, remark || '')
    } catch (e) {
      await showConflictError(e)
      return
    }
  } else if (action === 'submit') {
    const res = await api.submitActivity(activity.value.id)
    if (res.has_conflict) {
      const count = (res.conflict_details || res.conflicts || []).length
      ElMessage.warning(`检测到 ${count} 条冲突，等待管理员裁决`)
    }
  } else if (action === 'withdraw') await api.withdrawActivity(activity.value.id)
  else if (action === 'cancel') await api.cancelActivity(activity.value.id)
  ElMessage.success('操作成功')
  load()
}

async function onBind() {
  if (!bindEquipId.value) return ElMessage.warning('请选择设备')
  await api.bindEquipment({ activity: activity.value.id, equipment: bindEquipId.value, quantity: bindQuantity.value })
  ElMessage.success('绑定成功')
  bindEquipId.value = null
  load()
}
async function onConfirmEquipment(ae) {
  await api.confirmEquipment(ae.id)
  ElMessage.success('已出库')
  load()
}
async function onReturnEquipment(ae) {
  await api.returnEquipment(ae.id)
  ElMessage.success('已归还')
  load()
}

onMounted(load)
</script>

<style scoped>
.mb { margin-bottom: 16px; }
.detail-header { display: flex; justify-content: space-between; align-items: center; }
.detail-title { font-size: 18px; font-weight: 600; }
.registration-tip { margin-top: 16px; }
.registration-links { margin-top: 10px; display: flex; gap: 8px; }
.detail-cover { width: 100%; max-height: 260px; object-fit: cover; border-radius: 6px; margin-bottom: 12px; }
.markdown-body { line-height: 1.7; color: #606266; }
.action-bar { margin-top: 16px; display: flex; gap: 8px; flex-wrap: wrap; }
.remark { font-size: 12px; color: #909399; }
.empty { color: #909399; font-size: 13px; }
.equip-item { display: flex; align-items: center; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
.bind-row { display: flex; gap: 8px; align-items: center; }
</style>
