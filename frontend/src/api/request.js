import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

function firstErrorMessage(data) {
  if (!data) return ''
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return firstErrorMessage(data[0])
  if (typeof data === 'object') {
    for (const value of Object.values(data)) {
      const message = firstErrorMessage(value)
      if (message) return message
    }
  }
  return ''
}

// 统一 axios 实例：baseURL=/api，通过 vite 代理转发到 Django
const request = axios.create({
  baseURL: '/api',
  timeout: 20000,
})

// 请求拦截：自动携带 JWT
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('access')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：解包统一返回格式 { code, message, data }
request.interceptors.response.use(
  (response) => {
    // 文件流（Excel 导出）直接返回整个响应
    if (response.config.responseType === 'blob') {
      return response
    }
    const res = response.data
    // 统一格式 { code: 0, message: 'success', data: ... }
    if (res && typeof res === 'object' && 'code' in res) {
      if (res.code === 0) {
        return res.data
      }
      const message = firstErrorMessage(res.data) || (typeof res.message === 'string' ? res.message : '请求失败')
      ElMessage.error(message)
      return Promise.reject(new Error(message))
    }
    // 兼容无统一包裹的响应
    return res
  },
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      localStorage.removeItem('access')
      localStorage.removeItem('refresh')
      localStorage.removeItem('user')
      ElMessage.error('登录已过期，请重新登录')
      if (router.currentRoute.value.path !== '/login') {
        router.push('/login')
      }
    } else {
      const payload = error.response?.data
      const msg = firstErrorMessage(payload?.data) || payload?.message || error.message || '网络错误'
      ElMessage.error(typeof msg === 'string' ? msg : JSON.stringify(msg))
    }
    return Promise.reject(error)
  }
)

export default request
