<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../lib/api'
import { useAuth } from '../stores/auth'

const router = useRouter()
const auth = useAuth()
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)
const hasUsers = ref(true)
const registrationOpen = ref(false)
const creating = ref(false)

onMounted(async () => {
  const s = await api<{ has_users: boolean; registration_open: boolean }>('/auth/status')
  hasUsers.value = s.has_users
  registrationOpen.value = s.registration_open
  creating.value = !s.has_users
})

async function submit() {
  error.value = ''
  busy.value = true
  try {
    if (creating.value) await auth.register(username.value, password.value)
    else await auth.login(username.value, password.value)
    router.replace('/')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="wrap login">
      <h1>run-quest</h1>
      <p class="muted">
        {{ creating && !hasUsers ? 'Primeiro acesso: crie a conta de administrador deste servidor.' : creating ? 'Criar nova conta.' : 'Entre para ver seus treinos.' }}
      </p>
      <form class="panel list" @submit.prevent="submit">
        <label class="field">Usuario<input v-model="username" class="input" autocomplete="username" required minlength="3" /></label>
        <label class="field">
          Senha
          <input v-model="password" class="input" type="password" :autocomplete="creating ? 'new-password' : 'current-password'" required minlength="6" />
        </label>
        <div v-if="error" class="error">{{ error }}</div>
        <button class="btn primary" :disabled="busy">{{ creating ? 'Criar conta' : 'Entrar' }}</button>
        <button v-if="hasUsers && registrationOpen" type="button" class="btn small" @click="creating = !creating">
          {{ creating ? 'Ja tenho conta' : 'Criar uma conta' }}
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.login {
  max-width: 380px;
  padding-top: 12vh;
}
</style>
