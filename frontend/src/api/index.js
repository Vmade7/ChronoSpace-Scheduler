import { ElMessage } from 'element-plus'
import request from './request'

// ============================ 用户与认证 ============================
export const register = (data) => request.post('/users/register/', data)
export const login = (data) => request.post('/users/login/', data)
export const logout = () => request.post('/users/logout/')
export const changePassword = (data) => request.post('/users/change-password/', data)
export const verifyEmail = (token) => request.get(`/users/verify-email/${token}/`)
export const resendVerification = (email) => request.post('/users/resend-verification/', { email })
export const requestPasswordReset = (email) => request.post('/users/password-reset/', { email })
export const confirmPasswordReset = (token, password) => request.post(`/users/password-reset/${token}/`, { password })
export const getProfile = () => request.get('/users/profile/')
export const updateProfile = (data) => request.put('/users/profile/', data)
export const getUsers = (params) => request.get('/users/manage/', { params })
export const assignRole = (id, role) => request.post(`/users/manage/${id}/assign_role/`, { role })
export const resetUserPassword = (id, newPassword) =>
  request.post(`/users/manage/${id}/reset_password/`, { new_password: newPassword })
export const grantOrganizer = (id, reason = '') => request.post(`/users/manage/${id}/grant_organizer/`, { reason })
export const revokeOrganizer = (id, reason = '') => request.post(`/users/manage/${id}/revoke_organizer/`, { reason })
async function uploadMultipart(path, file) {
  const form = new FormData()
  form.append('file', file)
  const headers = {}
  const token = localStorage.getItem('access')
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(`/api${path}`, { method: 'POST', headers, body: form })
  let payload = {}
  try { payload = await response.json() } catch (e) { /* 非 JSON 错误 */ }
  if (!response.ok) {
    const message = payload?.data?.detail || payload?.data?.message || payload?.detail || payload?.message || '上传失败'
    ElMessage.error(typeof message === 'string' ? message : '上传失败')
    throw new Error(typeof message === 'string' ? message : '上传失败')
  }
  return payload?.data ?? payload
}

export const importLedger = (file) => uploadMultipart('/users/ledger/import/', file)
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
export const unlockActivity = (id) => request.post(`/activities/${id}/unlock/`)
export const createActivity = (data) => request.post('/activities/', data)
export const updateActivity = (id, data) => request.put(`/activities/${id}/`, data)
export const changeActivity = (id, data) => request.post(`/activities/${id}/change/`, data)
export const deleteActivity = (id) => request.delete(`/activities/${id}/`)
export const submitActivity = (id) => request.post(`/activities/${id}/submit/`)
export const approveActivity = (id, remark) => request.post(`/activities/${id}/approve/`, { remark })
export const rejectActivity = (id, remark) => request.post(`/activities/${id}/reject/`, { remark })
export const withdrawActivity = (id) => request.post(`/activities/${id}/withdraw/`)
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
export const updateActivityEquipment = (id, data) => request.patch(`/activities-equipment/${id}/`, data)
export const deleteActivityEquipment = (id) => request.delete(`/activities-equipment/${id}/`)
export const confirmEquipment = (id) => request.post(`/activities-equipment/${id}/confirm/`)
export const returnEquipment = (id) => request.post(`/activities-equipment/${id}/return_equipment/`)

// ============================ 活动报名 ============================
export const getPublicActivity = (shareCode) => request.get(`/public/activities/${shareCode}/`)
export const registerPublic = (shareCode, data) => request.post(`/public/activities/${shareCode}/registrations/`, data)
export const getPublicRegistration = (ticketCode) => request.get(`/public/registrations/${ticketCode}/`)
export const cancelPublicRegistration = (ticketCode) => request.post(`/public/registrations/${ticketCode}/cancel/`)
export const getMyRegistrations = (params) => request.get('/my-registrations/', { params })
export const getActivityRegistrations = (id, params) => request.get(`/activities/${id}/registrations/`, { params })
export const approveRegistration = (id) => request.post(`/registrations/${id}/approve/`)
export const rejectRegistration = (id, reason = '') => request.post(`/registrations/${id}/reject/`, { reason })
export const cancelRegistration = (id) => request.post(`/registrations/${id}/cancel/`)
export const checkInRegistration = (id) => request.post(`/registrations/${id}/check-in/`)
export const checkInByCode = (activityId, ticketCode) => request.post(`/activities/${activityId}/check-in/`, { ticket_code: ticketCode })
export const exportRegistrations = (id) => request.get(`/activities/${id}/registrations/export/`, { responseType: 'blob' })

// ============================ 智能推荐 ============================
export const recommend = (params) => request.get('/recommend/', { params })

// ============================ 使用确认 / 诚信度 ============================
export const confirmUsage = (data) => request.post('/usage/confirm/', data)
export const noShowUsage = (data) => request.post('/usage/no-show/', data)
export const getUsageLogs = (params) => request.get('/usage-logs/', { params })

// ============================ 统计 / 导出 ============================
export const getDashboard = () => request.get('/stats/dashboard/')
export const getVenueUsageStats = (params) => request.get('/stats/venue-usage/', { params })
export const getEquipmentUsageStats = (params) => request.get('/stats/equipment-usage/', { params })
export const getPeakHoursStats = (params) => request.get('/stats/peak-hours/', { params })
export const getDeptSummary = (params) => request.get('/stats/dept-summary/', { params })
export const getGovernanceStats = (params) => request.get('/stats/governance/', { params })
export const getMyStats = () => request.get('/stats/my-summary/')
export const exportActivities = () => request.get('/export/activities/', { responseType: 'blob' })
export const exportConflicts = () => request.get('/export/conflicts/', { responseType: 'blob' })

// ============================ 审计日志 ============================
export const getAuditLogs = (params) => request.get('/audit/', { params })

// ============================ 评论 / 点赞 / 收藏 ============================

// ============================ 消息通知 ============================
export const getNotifications = (params) => request.get('/notifications/', { params })
export const getUnreadCount = () => request.get('/notifications/unread_count/')
export const markRead = (id) => request.post(`/notifications/${id}/mark_read/`)
export const markAllRead = () => request.post('/notifications/mark_all_read/')

// ============================ 文件上传 ============================
export const uploadFile = (file) => uploadMultipart('/common/upload/', file)
