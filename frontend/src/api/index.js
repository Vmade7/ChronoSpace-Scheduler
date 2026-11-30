import request from './request'

// ============================ 用户与认证 ============================
export const register = (data) => request.post('/users/register/', data)
export const login = (data) => request.post('/users/login/', data)
export const logout = () => request.post('/users/logout/')
export const changePassword = (data) => request.post('/users/change-password/', data)
export const resetPassword = (data) => request.post('/users/reset-password/', data)
export const getProfile = () => request.get('/users/profile/')
export const updateProfile = (data) => request.put('/users/profile/', data)
export const getUsers = (params) => request.get('/users/manage/', { params })
export const assignRole = (id, role) => request.post(`/users/manage/${id}/assign_role/`, { role })
export const resetUserPassword = (id, newPassword) =>
  request.post(`/users/manage/${id}/reset_password/`, { new_password: newPassword })
export const toggleUserActive = (id) => request.post(`/users/manage/${id}/toggle_active/`)
export const grantOrganizer = (id, reason = '') => request.post(`/users/manage/${id}/grant_organizer/`, { reason })
export const revokeOrganizer = (id, reason = '') => request.post(`/users/manage/${id}/revoke_organizer/`, { reason })
export const importLedger = (file) => {
  const form = new FormData()
  form.append('file', file)
  return request.post('/users/ledger/import/', form, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export const getLedger = (params) => request.get('/users/ledger/', { params })

// ============================ 场地 / 设备 / 模板 ============================
export const getVenues = (params) => request.get('/venues/', { params })
export const createVenue = (data) => request.post('/venues/', data)
export const updateVenue = (id, data) => request.put(`/venues/${id}/`, data)
export const deleteVenue = (id) => request.delete(`/venues/${id}/`)

export const getEquipment = (params) => request.get('/equipment/', { params })
export const createEquipment = (data) => request.post('/equipment/', data)
export const updateEquipment = (id, data) => request.put(`/equipment/${id}/`, data)
export const deleteEquipment = (id) => request.delete(`/equipment/${id}/`)

export const getBundleTemplates = (params) => request.get('/bundles/templates/', { params })
export const createBundleTemplate = (data) => request.post('/bundles/templates/', data)
export const updateBundleTemplate = (id, data) => request.put(`/bundles/templates/${id}/`, data)
export const deleteBundleTemplate = (id) => request.delete(`/bundles/templates/${id}/`)

// ============================ 活动 ============================
export const getActivities = (params) => request.get('/activities/', { params })
export const getPublicActivities = (params) => request.get('/activities/public/', { params })
export const getActivity = (id) => request.get(`/activities/${id}/`)
export const registerActivity = (id) => request.post(`/activities/${id}/register/`)
export const cancelRegistration = (id) => request.post(`/activities/${id}/cancel-registration/`)
export const getMyRegistrations = (params) => request.get('/activities/my_registrations/', { params })
export const getActivityRegistrations = (id) => request.get(`/activities/${id}/registrations/`)
export const unlockActivity = (id) => request.post(`/activities/${id}/unlock/`)
export const createActivity = (data) => request.post('/activities/', data)
export const updateActivity = (id, data) => request.put(`/activities/${id}/`, data)
export const deleteActivity = (id) => request.delete(`/activities/${id}/`)
export const submitActivity = (id) => request.post(`/activities/${id}/submit/`)
export const approveActivity = (id, remark) => request.post(`/activities/${id}/approve/`, { remark })
export const rejectActivity = (id, remark) => request.post(`/activities/${id}/reject/`, { remark })
export const withdrawActivity = (id) => request.post(`/activities/${id}/withdraw/`)
export const startActivity = (id) => request.post(`/activities/${id}/start/`)
export const endActivity = (id) => request.post(`/activities/${id}/end/`)
export const cancelActivity = (id) => request.post(`/activities/${id}/cancel/`)
export const getStateLog = (id) => request.get(`/activities/${id}/state_log/`)
export const getConflictLogs = (params) => request.get('/conflict-logs/', { params })
export const resolveConflict = (id, data) => request.post(`/conflict-logs/${id}/resolve/`, data)

export const checkConflict = (data) => request.post('/conflicts/check/', data)
export const getActivityConflicts = (id) => request.get(`/activities/${id}/conflicts/`)
export const overrideActivity = (id, reason) => request.post(`/activities/${id}/override/`, { reason })

// 资源捆绑
export const getActivityEquipment = (params) => request.get('/activities-equipment/', { params })
export const bindEquipment = (data) => request.post('/activities-equipment/', data)
export const confirmEquipment = (id) => request.post(`/activities-equipment/${id}/confirm/`)
export const returnEquipment = (id) => request.post(`/activities-equipment/${id}/return_equipment/`)

// ============================ 智能推荐 ============================
export const recommend = (params) => request.get('/recommend/', { params })

// ============================ 签到 / 使用确认 / 诚信度 ============================
export const checkin = (data) => request.post('/checkin/', data)
export const getCheckinRecords = (params) => request.get('/checkin-records/', { params })
export const confirmUsage = (data) => request.post('/usage/confirm/', data)
export const noShowUsage = (data) => request.post('/usage/no-show/', data)
export const getUsageLogs = (params) => request.get('/usage-logs/', { params })
export const getIntegrity = (userId) => request.get(`/integrity/${userId}/`)
export const getIntegrityRanking = () => request.get('/integrity/ranking/')
export const getBlacklist = () => request.get('/integrity/blacklist/')

// ============================ 统计 / 导出 ============================
export const getDashboard = () => request.get('/stats/dashboard/')
export const getVenueUsageStats = () => request.get('/stats/venue-usage/')
export const getEquipmentUsageStats = () => request.get('/stats/equipment-usage/')
export const getPeakHoursStats = () => request.get('/stats/peak-hours/')
export const getDeptSummary = () => request.get('/stats/dept-summary/')
export const getMyStats = () => request.get('/stats/my-summary/')
export const exportActivities = () => request.get('/export/activities/', { responseType: 'blob' })

// ============================ 审计日志 ============================
export const getAuditLogs = (params) => request.get('/audit/', { params })

// ============================ 评论 / 点赞 / 收藏 ============================
export const getComments = (params) => request.get('/comments/', { params })
export const createComment = (data) => request.post('/comments/', data)
export const deleteComment = (id) => request.delete(`/comments/${id}/`)
export const toggleLike = (activity) => request.post('/likes/toggle/', { activity })
export const toggleFavorite = (activity) => request.post('/favorites/toggle/', { activity })
export const getLikes = (params) => request.get('/likes/', { params })
export const getFavorites = (params) => request.get('/favorites/', { params })

// ============================ 消息通知 ============================
export const getNotifications = (params) => request.get('/notifications/', { params })
export const getUnreadCount = () => request.get('/notifications/unread_count/')
export const markRead = (id) => request.post(`/notifications/${id}/mark_read/`)
export const markAllRead = () => request.post('/notifications/mark_all_read/')

// ============================ 文件上传 ============================
export const uploadFile = (file) => {
  const form = new FormData()
  form.append('file', file)
  return request.post('/common/upload/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
