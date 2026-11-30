import { defineStore } from 'pinia'
import * as api from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('access') || '',
    refresh: localStorage.getItem('refresh') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null'),
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role === 'ADMIN',
    isOrganizer: (state) => state.user?.role === 'ADMIN' || !!state.user?.is_organizer,
    role: (state) => state.user?.role || '',
    username: (state) => state.user?.username || '',
    displayName: (state) => state.user?.name || state.user?.username || '',
  },

  actions: {
    async login(username, password) {
      const data = await api.login({ username, password })
      this.token = data.access
      this.refresh = data.refresh
      this.user = data.user
      localStorage.setItem('access', data.access)
      localStorage.setItem('refresh', data.refresh)
      localStorage.setItem('user', JSON.stringify(data.user))
      return data
    },

    async register(payload) {
      return api.register(payload)
    },

    async fetchProfile() {
      const user = await api.getProfile()
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
      return user
    },

    can(permission) {
      if (this.isAdmin) return true
      if (['activity.create', 'activity.manage', 'registration.manage'].includes(permission)) {
        return this.isOrganizer
      }
      return true
    },

    logout() {
      this.token = ''
      this.refresh = ''
      this.user = null
      localStorage.removeItem('access')
      localStorage.removeItem('refresh')
      localStorage.removeItem('user')
    },
  },
})
