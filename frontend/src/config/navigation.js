/**
 * 左侧导航唯一数据源。
 *
 * 两级结构：section（一级分组） -> item（二级页面）。
 * - admin: 仅管理员可见
 * - organizerOnly: 仅组织者（或管理员）可见
 * 学生/教师默认共享同一套导航，只有被授权组织者后才出现“组织管理”。
 */
export const NAV_SECTIONS = [
  {
    key: 'workspace',
    title: '工作台',
    icon: 'Odometer',
    items: [
      { path: '/dashboard', title: '首页', icon: 'HomeFilled' },
      { path: '/calendar', title: '我的日历', icon: 'Calendar' },
      { path: '/my-stats', title: '我的统计', icon: 'TrendCharts' },
    ],
  },
  {
    key: 'activity',
    title: '活动',
    icon: 'Calendar',
    items: [
      { path: '/plaza', title: '活动广场', icon: 'Compass' },
      { path: '/my-registrations', title: '我的报名', icon: 'Tickets' },
      { path: '/recommend', title: '智能推荐', icon: 'MagicStick' },
    ],
  },
  {
    key: 'organizer',
    title: '组织管理',
    icon: 'EditPen',
    organizerOnly: true,
    items: [
      { path: '/activities', title: '我的活动', icon: 'List' },
      { path: '/activities/create', title: '发布活动', icon: 'Plus' },
      { path: '/checkin', title: '签到管理', icon: 'Checked' },
      { path: '/usage-confirm', title: '使用确认', icon: 'CircleCheck' },
    ],
  },
  {
    key: 'governance',
    title: '审批与冲突',
    icon: 'Stamp',
    admin: true,
    items: [
      { path: '/approval', title: '审批工作台', icon: 'Stamp' },
      { path: '/conflicts', title: '冲突检测', icon: 'Warning' },
      { path: '/heatmap', title: '冲突热力图', icon: 'Grid' },
    ],
  },
  {
    key: 'resources',
    title: '资源管理',
    icon: 'School',
    admin: true,
    items: [
      { path: '/venues', title: '场地资源', icon: 'School' },
      { path: '/equipment', title: '设备管理', icon: 'SetUp' },
      { path: '/bundle-templates', title: '捆绑模板', icon: 'Box' },
    ],
  },
  {
    key: 'analytics',
    title: '数据与审计',
    icon: 'DataAnalysis',
    admin: true,
    items: [
      { path: '/statistics', title: '统计报表', icon: 'DataAnalysis' },
      { path: '/audit', title: '审计日志', icon: 'Document' },
    ],
  },
  {
    key: 'system',
    title: '系统管理',
    icon: 'Setting',
    admin: true,
    items: [
      { path: '/users', title: '用户与授权', icon: 'User' },
    ],
  },
]

export function visibleSections(user) {
  const isAdmin = user?.role === 'ADMIN'
  const isOrganizer = isAdmin || !!user?.is_organizer
  return NAV_SECTIONS
    .filter((section) => (!section.admin || isAdmin) && (!section.organizerOnly || isOrganizer))
    .map((section) => ({
      ...section,
      items: section.items.filter((item) => !item.organizerOnly || isOrganizer),
    }))
    .filter((section) => section.items.length > 0)
}
