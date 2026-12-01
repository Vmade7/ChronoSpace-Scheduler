<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '76px' : '248px'" class="aside" :class="{ collapsed }">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">
          <i v-for="n in 9" :key="n"></i>
        </div>
        <div v-if="!collapsed" class="brand-text">
          <strong>校园资源调度</strong>
          <span>CAMPUS SCHEDULER</span>
        </div>
      </div>

      <el-scrollbar class="menu-scroll">
        <el-menu
          :default-active="activeMenu"
          :default-openeds="defaultOpeneds"
          :collapse="collapsed"
          :unique-opened="false"
          router
          class="menu"
        >
          <el-sub-menu v-for="section in sections" :key="section.key" :index="section.key">
            <template #title>
              <el-icon><component :is="section.icon" /></el-icon>
              <span>{{ section.title }}</span>
            </template>
            <el-menu-item v-for="item in section.items" :key="item.path" :index="item.path">
              <el-icon><component :is="item.icon" /></el-icon>
              <template #title>{{ item.title }}</template>
            </el-menu-item>
          </el-sub-menu>
        </el-menu>
      </el-scrollbar>

      <div v-if="!collapsed" class="aside-footer">
        <span class="status-dot"></span>
        <span>冲突治理 · v1.0</span>
      </div>
    </el-aside>

    <el-container class="body">
      <el-header class="header">
        <div class="header-left">
          <button v-if="canGoBack" class="back-btn" type="button" @click="goBack">
            <el-icon><ArrowLeft /></el-icon><span>返回</span>
          </button>
          <button class="icon-btn" type="button" :aria-label="collapsed ? '展开导航' : '收起导航'" @click="collapsed = !collapsed">
            <el-icon><Expand v-if="collapsed" /><Fold v-else /></el-icon>
          </button>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item>{{ activeSection?.title || '工作台' }}</el-breadcrumb-item>
            <el-breadcrumb-item>{{ activeItem?.title || route.meta.title || '页面' }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <el-badge :value="notifications.unreadCount" :hidden="notifications.unreadCount === 0" class="notify-badge">
            <button class="icon-btn" type="button" aria-label="消息通知" @click="$router.push('/notifications')">
              <el-icon><Bell /></el-icon>
            </button>
          </el-badge>
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" :src="auth.user?.avatar">{{ auth.displayName.charAt(0) }}</el-avatar>
              <span class="user-name">{{ auth.displayName }}</span>
              <el-tag size="small" :type="auth.isAdmin ? 'warning' : 'info'" effect="light">
                {{ auth.isAdmin ? '管理员' : '普通用户' }}
              </el-tag>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { useNotificationStore } from '../stores/notifications'
import { visibleSections } from '../config/navigation'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const collapsed = ref(false)
const notifications = useNotificationStore()

function syncCollapsed() {
  if (window.innerWidth < 900) collapsed.value = true
}

const sections = computed(() => visibleSections(auth.user))
const defaultOpeneds = computed(() => sections.value.map((section) => section.key))
const canGoBack = computed(() => route.name !== 'Dashboard')

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/dashboard')
}

const activeMenu = computed(() => {
  if (route.name === 'ActivityDetail' && !auth.isOrganizer) return '/plaza'
  return route.meta.activeMenu || route.path
})
const activeSection = computed(() =>
  sections.value.find((section) => section.items.some((item) => item.path === activeMenu.value))
)
const activeItem = computed(() =>
  activeSection.value?.items.find((item) => item.path === activeMenu.value)
)

function handleCommand(command) {
  if (command === 'logout') {
    ElMessageBox.confirm('确认退出登录吗？', '提示', { type: 'warning' })
      .then(() => {
        auth.logout()
        router.push('/login')
      })
      .catch(() => {})
  } else if (command === 'profile') {
    router.push('/profile')
  }
}

onMounted(async () => {
  syncCollapsed()
  window.addEventListener('resize', syncCollapsed)
  try {
    await auth.fetchProfile()
  } catch (e) {
    // token 失效由拦截器处理
  }
  await notifications.fetchUnread()
})

onBeforeUnmount(() => window.removeEventListener('resize', syncCollapsed))
</script>

<style scoped>
.layout {
  height: 100vh;
  background: var(--bg, #f6f7f9);
}

.aside {
  display: flex;
  flex-direction: column;
  background: #0b1626;
  border-right: 1px solid rgba(255, 255, 255, 0.06);
  transition: width 0.2s ease;
  overflow: hidden;
}

.brand {
  height: 72px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  flex-shrink: 0;
}

.brand-mark {
  width: 30px;
  height: 30px;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: repeat(3, 1fr);
  gap: 3px;
  flex-shrink: 0;
}

.brand-mark i {
  display: block;
  border-radius: 2px;
  background: #f59e0b;
  opacity: 0.9;
}

.brand-mark i:nth-child(3n + 1) { opacity: 0.55; }
.brand-mark i:nth-child(2n) { opacity: 0.75; }

.brand-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  white-space: nowrap;
}

.brand-text strong {
  color: #f8fafc;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.brand-text span {
  color: #64748b;
  font-size: 9px;
  letter-spacing: 0.14em;
}

.menu-scroll {
  flex: 1;
  min-height: 0;
  padding: 6px 0;
}

.menu {
  border-right: none;
  background: transparent;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: #9fb0c6;
  --el-menu-active-color: #fbbf24;
  --el-menu-hover-bg-color: rgba(255, 255, 255, 0.05);
  --el-menu-item-height: 36px;
  --el-menu-sub-item-height: 35px;
}

.menu :deep(.el-sub-menu__title) {
  height: 36px;
  padding-left: 20px !important;
  color: #7f93aa;
  font-size: 12px;
  letter-spacing: 0.08em;
}

.menu :deep(.el-sub-menu__title:hover) {
  color: #e2e8f0;
  background: rgba(255, 255, 255, 0.04);
}

.menu :deep(.el-sub-menu .el-menu-item) {
  height: 35px;
  margin: 0 10px;
  padding-left: 42px !important;
  border-radius: 8px;
  font-size: 14px;
  color: #aebdd0;
}

.menu :deep(.el-sub-menu .el-menu-item:hover) {
  color: #f8fafc;
  background: rgba(255, 255, 255, 0.06);
}

.menu :deep(.el-menu-item.is-active) {
  color: #fbbf24;
  background: rgba(245, 158, 11, 0.14);
  box-shadow: inset 3px 0 0 #f59e0b;
}

.menu :deep(.el-menu-item .el-icon),
.menu :deep(.el-sub-menu__title .el-icon) {
  color: currentColor;
}

.aside-footer {
  height: 36px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
  color: #64748b;
  font-size: 11px;
  white-space: nowrap;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.12);
}

.aside.collapsed .brand {
  justify-content: center;
  padding: 0;
}

.aside.collapsed .menu :deep(.el-sub-menu__title) {
  padding-left: 24px !important;
}

.body {
  min-width: 0;
}

.header {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #ffffff;
  border-bottom: 1px solid #e9edf3;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.icon-btn {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: #64748b;
  cursor: pointer;
  transition: all 0.15s ease;
}

.icon-btn:hover {
  color: #b45309;
  background: #fff7ed;
  border-color: #fed7aa;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 18px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  outline: none;
}

.user-name {
  font-size: 14px;
  color: #334155;
}

.main {
  padding: 26px 30px 40px;
  overflow-y: auto;
  background:
    radial-gradient(1100px 460px at 88% -12%, #fff7ed 0%, rgba(255, 247, 237, 0) 62%),
    #f6f7f9;
}

:global(.el-menu--vertical .el-menu--popup) {
  background: #0b1626;
}

:global(.el-menu--vertical .el-menu--popup .el-menu-item) {
  color: #aebdd0;
}

:global(.el-menu--vertical .el-menu--popup .el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.06);
  color: #f8fafc;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 30px;
  padding: 0 10px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #fff;
  color: #475569;
  font-size: 13px;
  cursor: pointer;
  transition: all .15s ease;
}

.back-btn:hover {
  color: #b45309;
  border-color: #fdba74;
  background: #fff7ed;
}

@media (max-width: 900px) {
  .header { padding: 0 14px; }
  .main { padding: 18px 14px 30px; }
  .user-name { display: none; }
  .back-btn span { display: none; }
}
</style>
