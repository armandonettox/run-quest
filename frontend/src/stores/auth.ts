import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, setToken, type User } from '../lib/api'

export const useAuth = defineStore('auth', () => {
  const user = ref<User | null>(null)

  async function load() {
    try {
      user.value = await api<User>('/auth/me')
    } catch {
      user.value = null
    }
  }

  async function login(username: string, password: string) {
    const r = await api<{ access_token: string }>('/auth/login', { form: { username, password } })
    setToken(r.access_token)
    await load()
  }

  async function register(username: string, password: string) {
    const r = await api<{ access_token: string }>('/auth/register', { json: { username, password } })
    setToken(r.access_token)
    await load()
  }

  function logout() {
    setToken(null)
    user.value = null
  }

  return { user, load, login, register, logout }
})
