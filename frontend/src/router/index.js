import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import MainLayout from '../layouts/MainLayout.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/verify-email',
    name: 'VerifyEmail',
    component: () => import('../views/VerifyEmail.vue'),
    meta: { public: true, title: '邮箱激活' },
  },
  {
    path: '/reset-password',
    name: 'ResetPassword',
    component: () => import('../views/ResetPassword.vue'),
    meta: { public: true, title: '重置密码' },
  },
  {
    path: '/r/:shareCode',
    name: 'PublicActivity',
    component: () => import('../views/PublicActivity.vue'),
    meta: { public: true, title: '活动报名' },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '首页' } },
      { path: 'plaza', name: 'ActivityPlaza', component: () => import('../views/ActivityPlaza.vue'), meta: { title: '活动广场' } },
      { path: 'activities', name: 'ActivityList', component: () => import('../views/ActivityList.vue'), meta: { title: '我的活动', requiresOrganizer: true } },
      { path: 'activities/create', name: 'ActivityCreate', component: () => import('../views/ActivityForm.vue'), meta: { title: '发布活动', activeMenu: '/activities/create', requiresOrganizer: true } },
      { path: 'activities/:id/edit', name: 'ActivityEdit', component: () => import('../views/ActivityForm.vue'), meta: { title: '编辑活动', activeMenu: '/activities', requiresOrganizer: true } },
      { path: 'activities/:id', name: 'ActivityDetail', component: () => import('../views/ActivityDetail.vue'), meta: { title: '活动详情', activeMenu: '/activities' } },
      { path: 'activities/:id/registrations', name: 'ActivityRegistrations', component: () => import('../views/RegistrationManage.vue'), meta: { title: '报名管理', activeMenu: '/activities', requiresOrganizer: true } },
      { path: 'recommend', name: 'Recommend', component: () => import('../views/Recommend.vue'), meta: { title: '智能推荐', requiresOrganizer: true } },
      { path: 'usage-confirm', name: 'UsageConfirm', component: () => import('../views/UsageConfirm.vue'), meta: { title: '场地使用确认', requiresOrganizer: true } },
      { path: 'my-registrations', name: 'MyRegistrations', component: () => import('../views/MyRegistrations.vue'), meta: { title: '我的报名' } },
      { path: 'calendar', name: 'Calendar', component: () => import('../views/Calendar.vue'), meta: { title: '我的日历' } },
      { path: 'my-stats', name: 'MyStats', component: () => import('../views/MyStats.vue'), meta: { title: '我的统计' } },
      { path: 'profile', name: 'Profile', component: () => import('../views/Profile.vue'), meta: { title: '个人中心' } },
      { path: 'notifications', name: 'Notifications', component: () => import('../views/Notifications.vue'), meta: { title: '消息通知' } },
      // 管理员
      { path: 'approval', name: 'Approval', component: () => import('../views/Approval.vue'), meta: { title: '审批管理', admin: true } },
      { path: 'conflicts', name: 'ConflictDetect', component: () => import('../views/ConflictDetect.vue'), meta: { title: '冲突检测中心', admin: true } },
      { path: 'heatmap', name: 'Heatmap', component: () => import('../views/Heatmap.vue'), meta: { title: '冲突热力图', admin: true } },
      { path: 'venues', name: 'VenueManage', component: () => import('../views/VenueManage.vue'), meta: { title: '场地资源管理', admin: true } },
      { path: 'equipment', name: 'EquipmentManage', component: () => import('../views/EquipmentManage.vue'), meta: { title: '设备管理', admin: true } },
      { path: 'bundle-templates', name: 'BundleTemplateManage', component: () => import('../views/BundleTemplateManage.vue'), meta: { title: '捆绑模板管理', admin: true } },
      { path: 'users', name: 'UserManage', component: () => import('../views/UserManage.vue'), meta: { title: '用户管理', admin: true } },
      { path: 'audit', name: 'AuditLog', component: () => import('../views/AuditLog.vue'), meta: { title: '审计日志', admin: true } },
      { path: 'statistics', name: 'Statistics', component: () => import('../views/Statistics.vue'), meta: { title: '统计报表', admin: true } },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('../views/NotFound.vue'),
    meta: { public: true, title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

// 权限路由守卫：未登录不能访问受保护页面；管理员路由需管理员角色
router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.meta.public) {
    return next()
  }
  if (!auth.isLoggedIn) {
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }
  if (to.meta.admin && !auth.isAdmin) {
    return next('/dashboard')
  }
  if (to.meta.requiresOrganizer && !auth.isOrganizer) {
    return next('/plaza')
  }
  next()
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} - ChronoSpace 时空序 · 校园时空调度平台` : 'ChronoSpace 时空序 · 校园时空调度平台'
})

export default router
