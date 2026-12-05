<template>
  <div class="public-page">
    <header class="public-header">
      <router-link to="/login" class="brand">
        <span class="brand-mark">C</span>
        <span><b>ChronoSpace</b><small>时空序 · 活动报名</small></span>
      </router-link>
      <router-link to="/login" class="login-link">登录</router-link>
    </header>

    <main class="public-main" v-loading="loading">
      <el-result v-if="error" icon="error" title="活动不可访问" :sub-title="error">
        <template #extra><router-link to="/plaza"><el-button>去活动广场</el-button></router-link></template>
      </el-result>

      <template v-else-if="activity">
        <section class="activity-hero">
          <div class="hero-copy">
            <div class="hero-tags">
              <el-tag effect="dark" type="warning">{{ typeMap[activity.type] || activity.type }}</el-tag>
              <span class="share-note">分享报名页</span>
            </div>
            <h1>{{ activity.name }}</h1>
            <p class="hero-desc">{{ activity.description ? activity.description.replace(/[#*`]/g, '').slice(0, 120) : '欢迎报名参加本次活动' }}</p>
            <div class="hero-meta">
              <span><el-icon><Calendar /></el-icon>{{ activity.date }}</span>
              <span><el-icon><Clock /></el-icon>{{ activity.start_time }}–{{ activity.end_time }}</span>
              <span><el-icon><Location /></el-icon>{{ activity.venue_name || '场地待定' }}</span>
            </div>
          </div>
          <div class="seat-card">
            <div class="seat-number">{{ activity.remaining_slots ?? '不限' }}</div>
            <div class="seat-label">剩余名额</div>
            <div class="seat-line"></div>
            <div class="seat-meta">已报名 {{ activity.registration_count }} 人</div>
            <div class="seat-meta" v-if="activity.registration_deadline">截止 {{ formatDate(activity.registration_deadline) }}</div>
          </div>
        </section>

        <section class="content-grid">
          <div class="intro-card">
            <h2>活动详情</h2>
            <div class="markdown-body" v-html="renderedDesc"></div>
            <el-descriptions :column="1" border class="info-list">
              <el-descriptions-item label="主办方">{{ activity.organizer_name }}</el-descriptions-item>
              <el-descriptions-item label="活动地点">{{ activity.venue_name || '待定' }}</el-descriptions-item>
              <el-descriptions-item label="预计人数">{{ activity.attendees }}</el-descriptions-item>
              <el-descriptions-item label="报名方式">{{ activity.registration_mode === 'MANUAL' ? '组织者审核' : '自动通过' }}</el-descriptions-item>
            </el-descriptions>
          </div>

          <div class="form-card">
            <template v-if="submitted">
              <div class="success-head">
                <el-icon class="success-icon"><CircleCheckFilled /></el-icon>
                <h2>{{ submitted.status === 'WAITLIST' ? '已进入候补' : submitted.status === 'PENDING' ? '报名已提交' : '报名成功' }}</h2>
                <p>{{ submitted.status === 'WAITLIST' ? '名额已满，有人取消时会按顺序递补。' : submitted.status === 'PENDING' ? '组织者审核后会通知你结果。' : '请保存下面的报名凭证，活动当天出示给组织者。' }}</p>
              </div>
              <div class="ticket-box">
                <span class="ticket-label">报名凭证</span>
                <strong>{{ submitted.ticket_code }}</strong>
                <el-tag :type="statusType(submitted.status)">{{ submitted.status_display }}</el-tag>
              </div>
              <div class="ticket-actions">
                <el-button plain @click="copyTicket">复制凭证</el-button>
                <el-button type="primary" plain @click="ticketVisible = true">凭证二维码</el-button>
                <el-button type="danger" plain :loading="cancelling" @click="cancelRegistration">取消报名</el-button>
              </div>
              <p class="form-note">如果页面关闭，可凭凭证联系组织者查询报名状态。</p>
            </template>

            <template v-else>
              <div class="form-title">
                <h2>填写报名信息</h2>
                <p>{{ activity.registration_open ? '信息仅用于本次活动组织' : '活动当前未开放报名' }}</p>
              </div>
              <el-alert v-if="!activity.registration_open" type="warning" :closable="false" show-icon style="margin-bottom: 16px">
                报名已关闭或活动尚未审批通过。
              </el-alert>
              <el-form ref="formRef" :model="form" :rules="rules" label-position="top" :disabled="!activity.registration_open">
                <el-form-item label="姓名" prop="name">
                  <el-input v-model="form.name" placeholder="请输入真实姓名" />
                </el-form-item>
                <el-form-item label="学号 / 工号" prop="identifier">
                  <el-input v-model="form.identifier" placeholder="用于签到核对" />
                </el-form-item>
                <el-form-item label="手机号" prop="phone">
                  <el-input v-model="form.phone" placeholder="方便组织者联系（可选）" />
                </el-form-item>
                <el-form-item label="邮箱" prop="email">
                  <el-input v-model="form.email" placeholder="接收报名通知（可选）" />
                </el-form-item>
                <el-form-item label="备注">
                  <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="有什么需要说明的？（可选）" />
                </el-form-item>
                <el-button class="submit-btn" type="primary" :loading="submitting" @click="submit(false)">
                  {{ activity.registration_mode === 'MANUAL' ? '提交报名，等待审核' : '确认报名' }}
                </el-button>
              </el-form>
              <p class="form-note">报名即表示你同意组织者使用以上信息进行活动联络与核销。</p>
            </template>
          </div>
        </section>
      </template>
    </main>

    <TicketQrDialog v-model="ticketVisible" :registration="submitted" />

    <footer class="public-footer">ChronoSpace 时空序 · 校园时空调度平台</footer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Calendar, Clock, Location, CircleCheckFilled } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import TicketQrDialog from '../components/TicketQrDialog.vue'
import * as api from '../api'

const route = useRoute()
const auth = useAuthStore()
const loading = ref(true)
const error = ref('')
const activity = ref(null)
const submitted = ref(null)
const submitting = ref(false)
const cancelling = ref(false)
const ticketVisible = ref(false)
const formRef = ref()
const form = reactive({ name: '', identifier: '', phone: '', email: '', remark: '' })
const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  identifier: [{ required: true, message: '请输入学号/工号', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
}
const typeMap = { LECTURE: '学术讲座', CLUB: '社团活动', SPORTS: '体育赛事', ART: '文艺汇演', MEETING: '会议', OTHER: '其他' }
const statusMap = { PENDING: '待审核', APPROVED: '已通过', WAITLIST: '候补中', CHECKED_IN: '已核销', REJECTED: '未通过', CANCELLED: '已取消' }
const renderedDesc = computed(() => marked.parse(activity.value?.description || '暂无活动介绍'))

function formatDate(value) {
  if (!value) return ''
  return String(value).replace('T', ' ').slice(0, 16)
}
function statusType(s) {
  return { APPROVED: 'success', WAITLIST: 'warning', PENDING: 'warning', CHECKED_IN: 'success', REJECTED: 'danger', CANCELLED: 'info' }[s] || 'info'
}
function apiError(e) {
  const body = e?.response?.data
  return body?.data || body || {}
}

async function load() {
  loading.value = true
  try {
    activity.value = await api.getPublicActivity(route.params.shareCode)
    if (auth.isLoggedIn && auth.user) {
      form.name = auth.user.name || ''
      form.identifier = auth.user.username || ''
      form.email = auth.user.email || ''
      form.phone = auth.user.phone || ''
    }
  } catch (e) {
    error.value = e?.response?.data?.message || '活动不存在或尚未开放报名'
  } finally {
    loading.value = false
  }
}

async function submit(force) {
  if (!force) await formRef.value.validate()
  submitting.value = true
  try {
    submitted.value = await api.registerPublic(route.params.shareCode, { ...form, force })
    ElMessage.success(submitted.value.status === 'WAITLIST' ? '已进入候补队列' : '报名提交成功')
  } catch (e) {
    const detail = apiError(e)
    if (detail.code === 'PERSONAL_SCHEDULE_CONFLICT' && !force) {
      const list = (detail.conflicts || []).map(c => `「${c.activity_name}」 ${c.date} ${c.start_time}-${c.end_time}`).join('\n')
      try {
        await ElMessageBox.confirm(`你已报名同一时段的活动：\n${list}\n\n是否仍要报名？`, '时间冲突提醒', {
          type: 'warning', confirmButtonText: '仍然报名', cancelButtonText: '取消',
        })
        await submit(true)
      } catch (err) { /* 用户取消 */ }
    } else {
      ElMessage.error(e?.response?.data?.message || detail.detail || '报名失败')
    }
  } finally {
    submitting.value = false
  }
}

async function copyTicket() {
  try {
    await navigator.clipboard.writeText(submitted.value.ticket_code)
    ElMessage.success('报名凭证已复制')
  } catch (e) {
    ElMessage.warning('复制失败，请手动记录')
  }
}

async function cancelRegistration() {
  await ElMessageBox.confirm('确认取消本次报名？取消后名额会释放给候补。', '取消报名', { type: 'warning' })
  cancelling.value = true
  try {
    submitted.value = await api.cancelPublicRegistration(submitted.value.ticket_code)
    ElMessage.success('已取消报名')
  } finally {
    cancelling.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.public-page { min-height: 100vh; background: #f4f0e7; color: #0f1b2d; }
.public-header { max-width: 1120px; margin: 0 auto; padding: 24px 24px 12px; display: flex; align-items: center; justify-content: space-between; }
.brand { display: flex; align-items: center; gap: 10px; color: inherit; text-decoration: none; }
.brand-mark { width: 34px; height: 34px; border-radius: 10px; background: #f5a623; color: #122033; display: grid; place-items: center; font-weight: 800; }
.brand b { display: block; font-size: 16px; }
.brand small { display: block; font-size: 10px; color: #8d7f6c; letter-spacing: .08em; margin-top: 2px; }
.login-link { color: #b87310; font-size: 13px; text-decoration: none; }
.public-main { max-width: 1120px; margin: 0 auto; padding: 16px 24px 48px; }
.activity-hero { display: flex; gap: 24px; justify-content: space-between; align-items: stretch; margin-bottom: 18px; padding: 28px 30px; border-radius: 22px; color: #fff; background: radial-gradient(600px 260px at 80% 0%, rgba(245,166,35,.28), transparent 70%), linear-gradient(135deg, #1b2b46, #0f1b2d); box-shadow: 0 18px 50px rgba(15,27,45,.14); }
.hero-tags { display: flex; align-items: center; gap: 10px; }
.share-note { font-size: 11px; color: #c7d4e6; letter-spacing: .08em; }
.hero-copy h1 { margin: 14px 0 10px; font-size: clamp(24px, 3vw, 36px); letter-spacing: -.03em; }
.hero-desc { margin: 0; color: #b7c6d9; font-size: 13px; max-width: 620px; line-height: 1.8; }
.hero-meta { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 20px; color: #dae5f2; font-size: 13px; }
.hero-meta span { display: inline-flex; gap: 6px; align-items: center; }
.seat-card { min-width: 150px; border: 1px solid rgba(255,255,255,.16); background: rgba(255,255,255,.06); border-radius: 16px; padding: 20px; display: flex; flex-direction: column; justify-content: center; align-items: center; }
.seat-number { font-size: 38px; font-weight: 800; color: #f5b34d; line-height: 1; }
.seat-label { font-size: 12px; color: #c7d4e6; margin-top: 8px; }
.seat-line { width: 34px; height: 1px; background: rgba(255,255,255,.22); margin: 14px 0; }
.seat-meta { font-size: 11px; color: #aebdd0; margin-top: 4px; }
.content-grid { display: grid; grid-template-columns: 1.1fr .9fr; gap: 18px; align-items: start; }
.intro-card, .form-card { background: #fff; border: 1px solid #eee8dd; border-radius: 20px; padding: 24px; box-shadow: 0 12px 36px rgba(35,47,68,.06); }
.intro-card h2, .form-title h2 { margin: 0 0 14px; font-size: 18px; }
.markdown-body { color: #526078; line-height: 1.8; font-size: 14px; }
.info-list { margin-top: 18px; }
.form-title p { margin: 4px 0 18px; color: #94a3b8; font-size: 12px; }
.submit-btn { width: 100%; height: 44px; border-radius: 10px; font-weight: 700; }
.form-note { color: #a39a8c; font-size: 11px; line-height: 1.7; margin: 14px 0 0; }
.success-head { text-align: center; padding: 12px 0 18px; }
.success-icon { font-size: 46px; color: #5aa469; }
.success-head h2 { margin: 12px 0 8px; }
.success-head p { color: #7c8ba1; font-size: 13px; line-height: 1.7; margin: 0; }
.ticket-box { border: 1px dashed #e8d7b8; background: #fffaf0; border-radius: 12px; padding: 16px; text-align: center; }
.ticket-label { display: block; color: #a18452; font-size: 11px; margin-bottom: 8px; }
.ticket-box strong { display: block; font-size: 20px; letter-spacing: .08em; color: #a86308; word-break: break-all; }
.ticket-box .el-tag { margin-top: 10px; }
.ticket-actions { display: flex; justify-content: center; gap: 10px; margin-top: 16px; }
.public-footer { text-align: center; color: #a89f91; font-size: 11px; padding: 0 0 28px; }
@media (max-width: 800px) {
  .activity-hero { display: block; padding: 22px; }
  .seat-card { margin-top: 18px; align-items: flex-start; }
  .content-grid { grid-template-columns: 1fr; }
  .public-main { padding: 8px 14px 36px; }
  .public-header { padding: 18px 14px 8px; }
}
</style>
