<template>
  <div class="auth-result">
    <el-card class="result-card" shadow="always">
      <el-result
        :icon="state === 'success' ? 'success' : state === 'error' ? 'error' : 'info'"
        :title="title"
        :sub-title="message"
      >
        <template #extra>
          <el-button v-if="state === 'success'" type="primary" @click="$router.push('/login')">前往登录</el-button>
          <el-button v-else-if="state === 'error'" @click="$router.push('/login')">返回登录</el-button>
          <el-button v-else loading>正在验证邮箱...</el-button>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import * as api from '../api'

const route = useRoute()
const state = ref('loading')
const message = ref('请稍候')
const title = computed(() => ({
  loading: '正在激活账号',
  success: '邮箱激活成功',
  error: '激活失败',
}[state.value]))

onMounted(async () => {
  const token = route.query.token
  if (!token) {
    state.value = 'error'
    message.value = '激活链接缺少 token，请重新打开邮件中的链接'
    return
  }
  try {
    const res = await api.verifyEmail(token)
    state.value = 'success'
    message.value = res.detail || '邮箱已激活，请使用账号密码登录'
  } catch (e) {
    state.value = 'error'
    message.value = e?.response?.data?.message || '激活链接无效或已过期，请重新注册或申请重发'
  }
})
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
.result-card { width: min(520px, 92vw); border-radius: 16px; }
</style>
