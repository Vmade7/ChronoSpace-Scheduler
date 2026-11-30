<template>
  <div class="register-page">
    <div class="register-card">
      <div class="register-title">
        <h2>注册账号</h2>
        <p>校园活动智能管理与资源调度平台</p>
      </div>
      <el-alert type="info" :closable="false" show-icon style="margin-bottom: 18px">
        注册前需由管理员导入人员台账；学号/工号与姓名必须匹配，身份（学生/教师）从台账继承。
      </el-alert>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="学号/工号" />
        </el-form-item>
        <el-form-item label="真实姓名" prop="name">
          <el-input v-model="form.name" placeholder="真实姓名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="至少6位" />
        </el-form-item>
        <el-form-item label="确认密码" prop="password2">
          <el-input v-model="form.password2" type="password" show-password placeholder="再次输入密码" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" placeholder="用于找回密码" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="选填" />
        </el-form-item>
        <el-form-item label="学院/部门">
          <el-input v-model="form.department" placeholder="选填" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" class="submit-btn" :loading="loading" @click="onSubmit">注 册</el-button>
        </el-form-item>
      </el-form>
      <div class="register-footer">
        <el-link type="primary" @click="$router.push('/login')">已有账号？返回登录</el-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({
  username: '', name: '', password: '', password2: '', phone: '', email: '', department: '',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  name: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }],
  password: [{ required: true, min: 6, message: '密码至少6位', trigger: 'blur' }],
  password2: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: (r, v, cb) => v === form.password ? cb() : cb(new Error('两次密码不一致')), trigger: 'blur' },
  ],
  phone: [{ required: true, message: '请输入手机号（用于找回密码）', trigger: 'blur' }],
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await auth.register(form)
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #ffa500 0%, #ff7b00 100%);
  padding: 40px 0;
}
.register-card {
  width: 440px;
  background: #fff;
  border-radius: 12px;
  padding: 36px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
}
.register-title {
  text-align: center;
  margin-bottom: 24px;
}
.register-title h2 {
  font-size: 20px;
}
.register-title p {
  font-size: 13px;
  color: #909399;
  margin-top: 6px;
}
.submit-btn {
  width: 100%;
}
.register-footer {
  text-align: center;
}
</style>
