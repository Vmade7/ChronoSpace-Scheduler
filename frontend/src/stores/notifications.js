import { defineStore } from 'pinia'
import * as api from '../api'

export const useNotificationStore = defineStore('notifications', {
  state: () => ({ unreadCount: 0 }),
  actions: {
    async fetchUnread() {
      try {
        const data = await api.getUnreadCount()
        this.unreadCount = data.unread_count || 0
      } catch {
        // 登录失效由 request 拦截器处理
      }
    },
    async markRead(id) {
      await api.markRead(id)
      await this.fetchUnread()
    },
    async markAllRead() {
      await api.markAllRead()
      this.unreadCount = 0
    },
  },
})
