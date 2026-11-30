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
            <el-descriptions-item label="优先级">{{ activity.priority }}</el-descriptions-item>
          </el-descriptions>

          <div class="action-bar">
            <el-button v-if="['DRAFT','REJECTED'].includes(activity.status) && isOwner" type="success" @click="doAction('submit')">提交审核</el-button>
            <el-button v-if="activity.status === 'PENDING' && isOwner" type="warning" @click="doAction('withdraw')">撤回</el-button>
            <el-button v-if="['DRAFT','PENDING','APPROVED'].includes(activity.status) && (isOwner || isAdmin)" type="danger" @click="doAction('cancel')">取消</el-button>
            <template v-if="isAdmin">
              <el-button v-if="activity.status === 'PENDING'" type="primary" @click="doAction('approve')">通过</el-button>
              <el-button v-if="activity.status === 'PENDING'" type="danger" plain @click="doAction('reject')">驳回</el-button>
              <el-button v-if="activity.status === 'APPROVED'" type="primary" @click="doAction('start')">开始活动</el-button>
              <el-button v-if="activity.status === 'IN_PROGRESS'" type="success" @click="doAction('end')">结束活动</el-button>
            </template>

            <template v-if="!isOwner && !isAdmin">
              <el-button
                v-if="activity.is_registered"
                type="warning"
                plain
                @click="onCancelRegistration"
              >取消报名</el-button>
              <el-button
                v-else
                type="primary"
                :disabled="activity.status !== 'APPROVED' || isFull"
                @click="onRegister"
              >{{ isFull ? '报名已满' : '报名活动' }}</el-button>
            </template>

            <el-button :type="liked ? 'danger' : 'default'" @click="onLike">
              <el-icon><Star /></el-icon> 点赞 ({{ likeCount }})
            </el-button>
            <el-button :type="favorited ? 'warning' : 'default'" @click="onFavorite">
              <el-icon><Collection /></el-icon> 收藏
            </el-button>
          </div>
        </el-card>

        <!-- 评论 -->
        <el-card shadow="never" class="mb">
          <template #header>评论 ({{ comments.length }})</template>
          <div class="comment-input">
            <el-input v-model="commentText" type="textarea" :rows="2" placeholder="写下你的评论..." />
            <el-button type="primary" style="margin-top: 8px" @click="onComment">发表评论</el-button>
          </div>
          <div v-for="c in comments" :key="c.id" class="comment-item">
            <el-avatar :size="28" :src="c.user_avatar">{{ (c.user_name || c.user_username).charAt(0) }}</el-avatar>
            <div class="comment-body">
              <div class="comment-meta">
                <span class="comment-user">{{ c.user_name || c.user_username }}</span>
                <span class="comment-time">{{ c.created_at }}</span>
                <el-button v-if="c.user === auth.user?.id" link type="danger" size="small" @click="onDeleteComment(c)">删除</el-button>
              </div>
              <div class="comment-content">{{ c.content }}</div>
            </div>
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

const route = useRoute()
const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)

const activity = ref(null)
const stateLog = ref([])
const comments = ref([])
const activityEquipment = ref([])
const equipmentList = ref([])
const likeCount = ref(0)
const liked = ref(false)
const favorited = ref(false)
const commentText = ref('')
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
const isFull = computed(() => {
  const a = activity.value
  return !!(a && a.attendees && a.registration_count >= a.attendees)
})
const renderedDesc = computed(() => marked.parse(activity.value?.description || '暂无描述'))

async function load() {
  const id = route.params.id
  const [act, log, commentData, aeData] = await Promise.all([
    api.getActivity(id),
    api.getStateLog(id),
    api.getComments({ activity: id }),
    api.getActivityEquipment({ activity: id }),
  ])
  activity.value = act
  stateLog.value = log
  comments.value = commentData.results || commentData
  activityEquipment.value = aeData.results || aeData

  try {
    const likes = await api.getLikes({ activity: id })
    likeCount.value = likes.count
    liked.value = (likes.results || []).some(l => l.user === auth.user?.id)
  } catch (e) { /* ignore */ }
  try {
    const favs = await api.getFavorites({ activity: id })
    favorited.value = (favs.results || []).some(f => f.user === auth.user?.id)
  } catch (e) { /* ignore */ }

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
  else if (action === 'start') await api.startActivity(activity.value.id)
  else if (action === 'end') await api.endActivity(activity.value.id)
  ElMessage.success('操作成功')
  load()
}

async function onRegister() {
  try {
    await api.registerActivity(activity.value.id)
    ElMessage.success('报名成功')
    load()
  } catch (e) {
    // 错误已由拦截器提示
  }
}

async function onCancelRegistration() {
  try {
    await ElMessageBox.confirm('确认取消报名？', '提示', { type: 'warning' })
  } catch {
    return
  }
  await api.cancelRegistration(activity.value.id)
  ElMessage.success('已取消报名')
  load()
}

async function onLike() {
  await api.toggleLike(activity.value.id)
  load()
}
async function onFavorite() {
  await api.toggleFavorite(activity.value.id)
  load()
}
async function onComment() {
  if (!commentText.value.trim()) return ElMessage.warning('评论内容不能为空')
  await api.createComment({ activity: activity.value.id, content: commentText.value })
  commentText.value = ''
  ElMessage.success('评论成功')
  load()
}
async function onDeleteComment(c) {
  await api.deleteComment(c.id)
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
.detail-cover { width: 100%; max-height: 260px; object-fit: cover; border-radius: 6px; margin-bottom: 12px; }
.markdown-body { line-height: 1.7; color: #606266; }
.action-bar { margin-top: 16px; display: flex; gap: 8px; flex-wrap: wrap; }
.comment-input { margin-bottom: 16px; }
.comment-item { display: flex; gap: 10px; padding: 12px 0; border-bottom: 1px solid #f0f0f0; }
.comment-body { flex: 1; }
.comment-meta { display: flex; align-items: center; gap: 8px; }
.comment-user { font-weight: 600; font-size: 13px; }
.comment-time { font-size: 12px; color: #909399; }
.comment-content { margin-top: 4px; font-size: 14px; }
.remark { font-size: 12px; color: #909399; }
.empty { color: #909399; font-size: 13px; }
.equip-item { display: flex; align-items: center; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
.bind-row { display: flex; gap: 8px; align-items: center; }
</style>
