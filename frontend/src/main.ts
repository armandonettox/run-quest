import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import { applyTheme } from './theme'
import { getToken } from './lib/api'
import { useAuth } from './stores/auth'
import './style.css'

applyTheme()

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('./views/LoginView.vue'), meta: { public: true } },
    { path: '/demo', component: () => import('./views/DemoView.vue'), meta: { public: true } },
    { path: '/', component: () => import('./views/HomeView.vue') },
    { path: '/workouts/new', component: () => import('./views/WorkoutEditView.vue') },
    { path: '/workouts/:id', component: () => import('./views/WorkoutEditView.vue') },
    { path: '/run/:workoutId', component: () => import('./views/RunLiveView.vue') },
    { path: '/runs/:id', component: () => import('./views/RunDetailView.vue') },
    { path: '/settings', component: () => import('./views/SettingsView.vue') },
  ],
})

const pinia = createPinia()
const app = createApp(App).use(pinia).use(router)

router.beforeEach(async (to) => {
  if (to.meta.public) return true
  if (!getToken()) return '/login'
  const auth = useAuth(pinia)
  if (!auth.user) await auth.load()
  return auth.user ? true : '/login'
})

app.mount('#app')
