<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-title">
        <h2>校园活动智能管理与资源调度平台</h2>
        <p>Web 开发技术课程大作业</p>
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
      <el-alert type="info" :closable="false" class="tip">
        测试账号：管理员 admin / admin123 · 普通用户 student / student123
      </el-alert>
    </div>

    <!-- 找回密码弹窗 -->
    <el-dialog v-model="resetVisible" title="找回密码" width="420px">
      <el-form ref="resetRef" :model="resetForm" :rules="resetRules" label-width="80px">
        <el-form-item label="用户名" prop="username"><el-input v-model="resetForm.username" /></el-form-item>
        <el-form-item label="手机号" prop="phone"><el-input v-model="resetForm.phone" placeholder="注册时填写的手机号" /></el-form-item>
        <el-form-item label="新密码" prop="new_password"><el-input v-model="resetForm.new_password" type="password" show-password /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="primary" @click="onReset">重置密码</el-button>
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
const resetRef = ref()
const resetForm = reactive({ username: '', phone: '', new_password: '' })
const resetRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  phone: [{ required: true, message: '请输入手机号', trigger: 'blur' }],
  new_password: [{ required: true, min: 6, message: '新密码至少6位', trigger: 'blur' }],
}

async function onReset() {
  await resetRef.value.validate()
  await api.resetPassword({ ...resetForm })
  ElMessage.success('密码重置成功，请使用新密码登录')
  resetVisible.value = false
  Object.assign(resetForm, { username: '', phone: '', new_password: '' })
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
