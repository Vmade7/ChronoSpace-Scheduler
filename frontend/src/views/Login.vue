<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-title">
        <h2>校园活动智能管理与资源调度平台</h2>
        <p>校园资源调度平台 · 常州工学院</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="onSubmit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" show-password :prefix-icon="Lock" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" class="submit-btn" :loading="loading" @click="onSubmit">登 录</el-button>
        </el-form-item>
      </el-form>
      <div class="login-footer">
        <el-link type="primary" @click="$router.push('/register')">没有账号？立即注册</el-link>
        <el-divider direction="vertical" />
        <el-link type="info" @click="resetVisible = true">忘记密码</el-link>
      </div>
      <el-alert v-if="route.query.registered" type="success" :closable="false" show-icon class="tip">
        注册成功，激活邮件已发送，请先查收邮箱完成验证。
      </el-alert>
      <el-alert type="info" :closable="false" class="tip">
        测试账号：admin/admin123（管理员）· student/student123（学生）· teacher/teacher123（教师）
      </el-alert>
    </div>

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
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'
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
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #ffa500 0%, #ff7b00 100%);
}
.login-card {
  width: 400px;
  background: #fff;
  border-radius: 12px;
  padding: 40px 36px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
}
.login-title {
  text-align: center;
  margin-bottom: 28px;
}
.login-title h2 {
  font-size: 18px;
  color: #303133;
}
.login-title p {
  font-size: 13px;
  color: #909399;
  margin-top: 6px;
}
.submit-btn {
  width: 100%;
}
.login-footer {
  text-align: center;
  margin: 8px 0 16px;
}
.tip {
  font-size: 12px;
}
</style>
