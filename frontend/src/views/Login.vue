<template>
  <div class="login-page">
    <section class="visual-panel">
      <div class="visual-top">
        <div class="visual-brand">
          <div class="brand-dot"><span></span><span></span><span></span></div>
          <div>
            <strong>ChronoSpace</strong>
            <small>时空序</small>
          </div>
        </div>
        <span class="visual-badge">Campus Scheduling</span>
      </div>

      <AuthArtwork class="visual-art" />

      <div class="visual-copy">
        <p class="eyebrow">TIME × SPACE</p>
        <h1>让每一段时间<br />都有合适的空间。</h1>
        <p class="visual-desc">面向校园有限资源的时间—空间协同调度平台</p>
        <div class="visual-tags">
          <span>冲突检测</span>
          <span>资源调度</span>
          <span>数据治理</span>
        </div>
      </div>
    </section>

    <section class="form-panel">
      <div class="login-card">
        <div class="login-heading">
          <div class="mini-brand">ChronoSpace <span>/ 时空序</span></div>
          <h2>欢迎回来</h2>
          <p>登录后继续安排校园里的每一场活动</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="onSubmit">
          <el-form-item prop="username">
            <el-input v-model="form.username" placeholder="学号 / 工号 / 用户名" :prefix-icon="User" autocomplete="username" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="form.password" type="password" placeholder="密码" show-password :prefix-icon="Lock" autocomplete="current-password" />
          </el-form-item>
          <el-form-item class="submit-item">
            <el-button type="primary" class="submit-btn" :loading="loading" @click="onSubmit">
              进入时空调度台
              <el-icon class="submit-arrow"><Right /></el-icon>
            </el-button>
          </el-form-item>
        </el-form>

        <div class="login-footer">
          <el-link type="primary" :underline="false" @click="$router.push('/register')">创建账号</el-link>
          <span class="footer-dot">·</span>
          <el-link type="info" :underline="false" @click="resetVisible = true">忘记密码</el-link>
        </div>

        <el-alert v-if="route.query.registered" type="success" :closable="false" show-icon class="tip">
          注册成功，激活邮件已发送，请先查收邮箱完成验证。
        </el-alert>

        <div class="demo-account">
          <span class="demo-label">体验账号</span>
          <span>admin / admin123</span>
        </div>
      </div>

      <p class="page-note">ChronoSpace · 常州工学院校园资源调度</p>
    </section>

    <!-- 找回密码：发送邮箱重置链接 -->
    <el-dialog v-model="resetVisible" title="通过邮箱重置密码" width="440px">
      <el-alert type="info" :closable="false" show-icon style="margin-bottom: 14px">
        输入注册邮箱，我们会发送一封 30 分钟内有效、只能使用一次的重置链接。
      </el-alert>
      <el-form ref="resetRef" :model="resetForm" :rules="resetRules" label-width="80px">
        <el-form-item label="邮箱" prop="email"><el-input v-model="resetForm.email" placeholder="注册时使用的邮箱" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetLoading" @click="onReset">发送重置链接</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Right } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'
import AuthArtwork from '../components/AuthArtwork.vue'
import * as api from '../api'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const resetVisible = ref(false)
const resetLoading = ref(false)
const resetRef = ref()
const resetForm = reactive({ email: '' })
const resetRules = {
  email: [
    { required: true, message: '请输入注册邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
}

async function onReset() {
  await resetRef.value.validate()
  resetLoading.value = true
  try {
    await api.requestPasswordReset(resetForm.email.trim())
    ElMessage.success('如果该邮箱已注册，重置邮件已发送，请查收')
    resetVisible.value = false
    resetForm.email = ''
  } finally {
    resetLoading.value = false
  }
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success('登录成功')
    router.push(route.query.redirect || '/dashboard')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(420px, .88fr);
  background: #f4f0e7;
}

/* ---------- left visual ---------- */
.visual-panel {
  position: relative;
  overflow: hidden;
  padding: 42px 54px 34px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background:
    radial-gradient(700px 520px at 78% 16%, rgba(245, 158, 11, .15), transparent 65%),
    radial-gradient(600px 450px at 12% 82%, rgba(56, 189, 248, .10), transparent 70%),
    linear-gradient(145deg, #1b2b46 0%, #101a2c 65%, #0b1424 100%);
  color: #f8f5ee;
}
.visual-panel::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255, 255, 255, .11) 1px, transparent 1px);
  background-size: 22px 22px;
  mask-image: linear-gradient(to bottom, rgba(0, 0, 0, .6), transparent 70%);
  pointer-events: none;
}

.visual-top { position: relative; z-index: 2; display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.visual-brand { display: flex; align-items: center; gap: 12px; }
.brand-dot {
  width: 38px; height: 38px; border-radius: 11px;
  background: #f5a623; display: flex; align-items: center; justify-content: center; gap: 3px;
  box-shadow: 0 8px 22px rgba(245, 166, 35, .3);
}
.brand-dot span { width: 4px; border-radius: 3px; background: #122033; }
.brand-dot span:nth-child(1) { height: 10px; }
.brand-dot span:nth-child(2) { height: 18px; }
.brand-dot span:nth-child(3) { height: 13px; }
.visual-brand strong { display: block; font-size: 19px; letter-spacing: .01em; color: #fff; }
.visual-brand small { display: block; margin-top: 2px; font-size: 11px; letter-spacing: .2em; color: #f5c887; }
.visual-badge {
  font-size: 10px; letter-spacing: .16em; text-transform: uppercase;
  color: #cbd8e8; border: 1px solid rgba(203, 216, 232, .24);
  padding: 7px 10px; border-radius: 999px;
}

.visual-art {
  position: relative;
  z-index: 1;
  width: min(100%, 540px);
  margin: -6px auto -22px;
  align-self: center;
}

.visual-copy { position: relative; z-index: 2; max-width: 430px; }
.eyebrow { font-size: 10px; letter-spacing: .28em; color: #f5a623; font-weight: 700; margin: 0 0 12px; }
.visual-copy h1 { font-size: clamp(28px, 3vw, 42px); line-height: 1.24; letter-spacing: -.03em; margin: 0; color: #fff; font-weight: 700; }
.visual-desc { margin: 14px 0 0; font-size: 13px; line-height: 1.8; color: #aebdd0; }
.visual-tags { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; }
.visual-tags span {
  font-size: 11px; color: #e8eef6; padding: 6px 10px;
  border: 1px solid rgba(203, 216, 232, .2); border-radius: 999px;
  background: rgba(255, 255, 255, .035);
}

/* ---------- right form ---------- */
.form-panel {
  position: relative;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 44px 28px 28px;
  background:
    radial-gradient(420px 260px at 10% 0%, rgba(245, 166, 35, .12), transparent 70%),
    #f4f0e7;
}
.form-panel::before {
  content: "";
  position: absolute; width: 240px; height: 240px; right: -80px; bottom: -70px;
  border: 1px dashed rgba(15, 27, 45, .14); border-radius: 50%;
  pointer-events: none;
}
.login-card {
  width: min(400px, 100%);
  background: rgba(255, 255, 255, .93);
  border: 1px solid rgba(255, 255, 255, .8);
  border-radius: 24px;
  padding: 38px 38px 30px;
  box-shadow: 0 24px 70px rgba(35, 47, 68, .13);
  backdrop-filter: blur(12px);
  position: relative;
  z-index: 1;
}
.login-heading { margin-bottom: 26px; }
.mini-brand { font-size: 11px; font-weight: 800; letter-spacing: .04em; color: #d97706; }
.mini-brand span { color: #94a3b8; font-weight: 500; letter-spacing: .1em; }
.login-heading h2 { margin: 12px 0 7px; font-size: 28px; letter-spacing: -.03em; color: #0f1b2d; }
.login-heading p { margin: 0; font-size: 13px; line-height: 1.7; color: #7c8ba1; }

.login-card :deep(.el-input__wrapper) {
  min-height: 48px; border-radius: 11px;
  box-shadow: 0 0 0 1px #e6e1d8 inset;
  background: #fdfcf9;
}
.login-card :deep(.el-input__wrapper.is-focus) { box-shadow: 0 0 0 1px #f5a623 inset; }
.login-card :deep(.el-input__prefix) { color: #b5a891; }
.submit-item { margin-bottom: 12px; }
.submit-btn {
  width: 100%; height: 48px; border-radius: 11px; border: 0;
  font-weight: 700; letter-spacing: .02em;
  background: linear-gradient(135deg, #f5a623, #d97706);
  box-shadow: 0 10px 24px rgba(217, 119, 6, .22);
}
.submit-btn:hover { background: linear-gradient(135deg, #ffb84d, #e57714); }
.submit-arrow { margin-left: 6px; }

.login-footer { display: flex; justify-content: center; align-items: center; gap: 9px; font-size: 13px; margin: 6px 0 16px; }
.footer-dot { color: #cbd5e1; }
.tip { margin-top: 6px; font-size: 12px; }
.demo-account {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  margin-top: 18px; padding-top: 15px; border-top: 1px dashed #e7e1d6;
  color: #94a3b8; font-size: 11px;
}
.demo-label { color: #b5a891; letter-spacing: .1em; }
.page-note { margin: 18px 0 0; font-size: 11px; letter-spacing: .03em; color: #a89f91; }

@media (max-width: 960px) {
  .login-page { display: block; }
  .visual-panel { display: none; }
  .form-panel { min-height: 100vh; padding: 28px 18px; }
  .login-card { padding: 30px 24px 24px; }
}
</style>
