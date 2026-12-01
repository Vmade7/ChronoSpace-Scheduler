<template>
  <div class="auth-result">
    <el-card class="result-card" shadow="always">
      <template #header>
        <div class="card-title">设置新密码</div>
      </template>
      <el-alert v-if="!token" type="error" :closable="false" show-icon title="重置链接缺少 token，请重新申请" />
      <template v-else>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
          <el-form-item label="新密码" prop="password">
            <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位" />
          </el-form-item>
          <el-form-item label="确认密码" prop="confirm">
            <el-input v-model="form.confirm" type="password" show-password placeholder="再次输入" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="loading" @click="onSubmit">重置密码</el-button>
            <el-button @click="$router.push('/login')">返回登录</el-button>
          </el-form-item>
        </el-form>
      </template>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as api from '../api'

const route = useRoute()
const router = useRouter()
const token = route.query.token || ''
const formRef = ref()
const loading = ref(false)
const form = reactive({ password: '', confirm: '' })
const rules = {
  password: [{ required: true, min: 6, message: '密码至少 6 位', trigger: 'blur' }],
  confirm: [{
    validator: (r, v, cb) => v === form.password ? cb() : cb(new Error('两次密码不一致')),
    trigger: 'blur',
  }],
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await api.confirmPasswordReset(token, form.password)
    ElMessage.success('密码已重置，请使用新密码登录')
    router.push('/login')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-result {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f6f7f9;
  padding: 24px;
}
.result-card { width: min(480px, 92vw); border-radius: 16px; }
.card-title { font-size: 18px; font-weight: 600; }
</style>
