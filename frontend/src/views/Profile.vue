<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>个人信息</template>
          <div class="avatar-wrap">
            <el-upload :show-file-list="false" :http-request="doUploadAvatar" accept="image/*">
              <el-avatar :size="80" :src="profile.avatar">{{ auth.displayName.charAt(0) }}</el-avatar>
              <div class="avatar-tip">点击更换头像</div>
            </el-upload>
            <div class="integrity">
              我的诚信分：<b class="score">{{ integrity }}</b>
              <el-rate :model-value="Math.round(integrity / 20)" disabled />
            </div>
          </div>

          <el-form :model="profile" label-width="90px" style="margin-top: 16px">
            <el-form-item label="账号"><el-input :model-value="profile.username" disabled /></el-form-item>
            <el-form-item label="角色">
              <el-tag :type="auth.isAdmin ? 'warning' : 'info'">{{ auth.isAdmin ? '管理员' : '普通用户' }}</el-tag>
            </el-form-item>
            <el-form-item label="姓名"><el-input v-model="profile.name" /></el-form-item>
            <el-form-item label="电话"><el-input v-model="profile.phone" /></el-form-item>
            <el-form-item label="邮箱"><el-input v-model="profile.email" /></el-form-item>
            <el-form-item label="学院/部门"><el-input v-model="profile.department" /></el-form-item>
            <el-form-item>
              <el-button type="primary" @click="onSaveProfile">保存</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card shadow="never">
          <template #header>修改密码</template>
          <el-form ref="pwdRef" :model="pwdForm" :rules="pwdRules" label-width="90px">
            <el-form-item label="原密码" prop="old_password">
              <el-input v-model="pwdForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="pwdForm.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认新密码" prop="confirm">
              <el-input v-model="pwdForm.confirm" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="onChangePwd">修改密码</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'

const auth = useAuthStore()
const profile = reactive({ name: '', phone: '', email: '', department: '', avatar: '' })
const integrity = ref(100)
const pwdRef = ref()
const pwdForm = reactive({ old_password: '', new_password: '', confirm: '' })
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [{ required: true, min: 6, message: '新密码至少6位', trigger: 'blur' }],
  confirm: [{ validator: (r, v, cb) => v === pwdForm.new_password ? cb() : cb(new Error('两次密码不一致')), trigger: 'blur' }],
}

async function load() {
  const user = await api.getProfile()
  Object.assign(profile, {
    name: user.name, phone: user.phone, email: user.email,
    department: user.department, avatar: user.avatar || '',
  })
  try {
    const rec = await api.getIntegrity(auth.user?.id)
    integrity.value = rec.integrity_score
  } catch (e) { /* ignore */ }
}

async function doUploadAvatar(options) {
  const data = await api.uploadFile(options.file)
  await api.updateProfile({ avatar: data.url })
  profile.avatar = data.url
  await auth.fetchProfile()
  ElMessage.success('头像已更新')
}

async function onSaveProfile() {
  await api.updateProfile({
    name: profile.name, phone: profile.phone, email: profile.email, department: profile.department,
  })
  await auth.fetchProfile()
  ElMessage.success('已保存')
}

async function onChangePwd() {
  await pwdRef.value.validate()
  await api.changePassword({ old_password: pwdForm.old_password, new_password: pwdForm.new_password })
  ElMessage.success('密码修改成功')
  Object.assign(pwdForm, { old_password: '', new_password: '', confirm: '' })
}

onMounted(load)
</script>

<style scoped>
.avatar-wrap { display: flex; align-items: center; gap: 24px; }
.avatar-tip { font-size: 12px; color: #909399; margin-top: 6px; text-align: center; }
.integrity { text-align: center; }
.score { font-size: 28px; color: #ffa500; }
</style>
