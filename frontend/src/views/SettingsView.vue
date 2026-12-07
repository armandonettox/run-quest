<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, type Run } from '../lib/api'
import { useAuth } from '../stores/auth'

const route = useRoute()
const auth = useAuth()
const error = ref('')
const info = ref('')
const imported = ref<Run | null>(null)
const busy = ref(false)

onMounted(async () => {
  if (route.query.strava === 'ok') {
    info.value = 'Strava conectado.'
    await auth.load()
  } else if (route.query.strava === 'erro') {
    error.value = 'Nao foi possivel conectar ao Strava. Tente de novo.'
  }
})

async function run(action: () => Promise<void>) {
  error.value = ''
  info.value = ''
  busy.value = true
  try {
    await action()
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}

const connect = () =>
  run(async () => {
    const r = await api<{ url: string }>('/strava/auth-url')
    location.href = r.url
  })

const sync = () =>
  run(async () => {
    const r = await api<{ imported: number }>('/strava/sync', { method: 'POST' })
    info.value = r.imported ? `${r.imported} corridas importadas do Strava.` : 'Nada novo no Strava.'
  })

const disconnect = () =>
  run(async () => {
    await api('/strava/disconnect', { method: 'DELETE' })
    await auth.load()
    info.value = 'Strava desconectado.'
  })

function upload(ev: Event) {
  const file = (ev.target as HTMLInputElement).files?.[0]
  if (!file) return
  run(async () => {
    const body = new FormData()
    body.append('file', file)
    imported.value = await api<Run>('/import/file', { body })
    info.value = 'Arquivo importado.'
  })
  ;(ev.target as HTMLInputElement).value = ''
}
</script>

<template>
  <div class="page">
    <div class="wrap">
      <div class="row spread">
        <h1>Strava e importar</h1>
        <router-link class="btn small" to="/">Voltar</router-link>
      </div>

      <div v-if="info" class="ok" style="margin-top: 10px">{{ info }}</div>
      <div v-if="error" class="error" style="margin-top: 10px">{{ error }}</div>

      <h2>Strava</h2>
      <div class="panel list">
        <div v-if="auth.user?.strava_connected">
          <b>Conta conectada.</b>
          <div class="muted">Importe suas corridas ou envie as daqui pelo replay de cada corrida.</div>
          <div class="row" style="margin-top: 10px">
            <button class="btn primary" :disabled="busy" @click="sync">Importar corridas do Strava</button>
            <button class="btn danger" :disabled="busy" @click="disconnect">Desconectar</button>
          </div>
        </div>
        <div v-else>
          <div class="muted">
            Conecte para importar suas corridas e enviar as feitas aqui. O servidor precisa ter STRAVA_CLIENT_ID e STRAVA_CLIENT_SECRET
            configurados (veja o README).
          </div>
          <button class="btn primary" style="margin-top: 10px" :disabled="busy" @click="connect">Conectar ao Strava</button>
        </div>
      </div>

      <h2>Importar arquivo</h2>
      <div class="panel">
        <div class="muted">Envie um arquivo .gpx ou .fit de qualquer relogio ou app.</div>
        <input class="input" style="margin-top: 10px" type="file" accept=".gpx,.fit" :disabled="busy" @change="upload" />
        <router-link v-if="imported" class="btn small" style="margin-top: 10px; display: inline-block" :to="`/runs/${imported.id}`">Ver replay da corrida importada</router-link>
      </div>
    </div>
  </div>
</template>
