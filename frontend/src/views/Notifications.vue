<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">消息通知</div>
      <el-button size="small" @click="onMarkAll">全部标记已读</el-button>
    </div>

    <div class="toolbar">
      <el-select v-model="typeFilter" placeholder="通知类型" clearable style="width: 160px" @change="load">
        <el-option label="审批" value="APPROVAL" />
        <el-option label="授权" value="AUTHORIZATION" />
        <el-option label="系统" value="SYSTEM" />
      </el-select>
    </div>

    <el-tabs v-model="filter" @tab-change="load">
      <el-tab-pane label="全部" name="" />
      <el-tab-pane label="未读" name="false" />
    </el-tabs>

    <el-empty v-if="rows.length === 0" description="暂无通知" />
    <div v-for="n in rows" :key="n.id" class="notify-item" :class="{ unread: !n.is_read }" @click="onRead(n)">
      <div class="notify-title">
        <el-tag size="small" :type="typeTag(n.type)">{{ typeText(n.type) }}</el-tag>
        <span class="notify-text">{{ n.title }}</span>
        <el-badge v-if="!n.is_read" is-dot />
      </div>
      <div class="notify-content">{{ n.content }}</div>
      <div class="notify-time">{{ n.created_at }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as api from '../api'
import { useNotificationStore } from '../stores/notifications'

const rows = ref([])
const filter = ref('')
const typeFilter = ref('')
const notificationStore = useNotificationStore()

function typeText(t) {
  return { APPROVAL: '审批', SYSTEM: '系统', AUTHORIZATION: '授权' }[t] || t
}
function typeTag(t) {
  return { APPROVAL: 'warning', SYSTEM: 'info', AUTHORIZATION: 'success' }[t] || 'info'
}

async function load() {
  const params = { page_size: 100 }
  if (filter.value) params.is_read = filter.value
  if (typeFilter.value) params.type = typeFilter.value
  const data = await api.getNotifications(params)
  rows.value = data.results || data
}

async function onRead(n) {
  if (!n.is_read) {
    await notificationStore.markRead(n.id)
    load()
  }
}

async function onMarkAll() {
  await notificationStore.markAllRead()
  load()
}

onMounted(async () => {
  await load()
  await notificationStore.fetchUnread()
})
</script>

<style scoped>
.notify-item {
  padding: 14px;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
}
.notify-item.unread { background: #fdf6ec; }
.notify-title { display: flex; align-items: center; gap: 8px; }
.notify-text { font-weight: 600; font-size: 14px; }
.notify-content { font-size: 13px; color: #606266; margin-top: 6px; }
.notify-time { font-size: 12px; color: #909399; margin-top: 6px; }
</style>
