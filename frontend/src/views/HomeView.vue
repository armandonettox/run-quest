<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type Run, type Workout } from '../lib/api'
import { clock, km, pace } from '../lib/format'
import { kindColor } from '../theme'
import { useAuth } from '../stores/auth'

const router = useRouter()
const auth = useAuth()
const workouts = ref<Workout[]>([])
const runs = ref<Run[]>([])
const error = ref('')

async function load() {
  try {
    ;[workouts.value, runs.value] = await Promise.all([api<Workout[]>('/workouts'), api<Run[]>('/runs?limit=20')])
  } catch (e) {
    error.value = (e as Error).message
  }
}
onMounted(load)

async function removeWorkout(w: Workout) {
  if (!confirm(`Apagar o treino "${w.name}"?`)) return
  await api(`/workouts/${w.id}`, { method: 'DELETE' })
  await load()
}

async function finishRun(r: Run) {
  await api(`/runs/${r.id}/finish`, { method: 'POST' })
  await load()
}

function runPace(r: Run) {
  return r.distance_m > 50 ? pace((r.duration_s / r.distance_m) * 1000) : '--:--'
}

function when(iso: string) {
  return new Date(iso).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

function logout() {
  auth.logout()
  router.replace('/login')
}

const sourceLabel = { live: 'Ao vivo', file: 'Arquivo', strava: 'Strava' }
</script>

<template>
  <div class="page">
    <div class="wrap">
      <div class="row spread">
        <div>
          <h1>Ola, {{ auth.user?.username }}</h1>
          <div class="muted">Seus treinos e corridas</div>
        </div>
        <div class="row">
          <router-link class="btn small" to="/settings">Strava e importar</router-link>
          <button class="btn small" @click="logout">Sair</button>
        </div>
      </div>

      <div class="row" style="margin-top: 18px">
        <router-link class="btn primary" to="/workouts/new">Novo treino</router-link>
        <router-link class="btn" to="/run/free">Corrida livre</router-link>
        <router-link class="btn" to="/demo">Ver demo animada</router-link>
      </div>

      <div v-if="error" class="error" style="margin-top: 12px">{{ error }}</div>

      <h2>Treinos</h2>
      <div v-if="!workouts.length" class="panel muted">Nenhum treino ainda. Crie o primeiro em "Novo treino".</div>
      <div class="list">
        <div v-for="w in workouts" :key="w.id" class="panel">
          <div class="row spread">
            <div>
              <b>{{ w.name }}</b>
              <span class="muted"> - {{ km(w.total_m) }} km, {{ w.segments.length }} etapas</span>
            </div>
            <div class="row">
              <router-link class="btn primary small" :to="`/run/${w.id}`">Correr</router-link>
              <router-link class="btn small" :to="`/workouts/${w.id}`">Editar</router-link>
              <button class="btn danger small" @click="removeWorkout(w)">Apagar</button>
            </div>
          </div>
          <div class="bar" style="margin-top: 10px">
            <i v-for="(s, i) in w.segments" :key="i" :style="{ width: (s.distance_m / w.total_m) * 100 + '%', background: kindColor[s.kind] }" :title="s.label"></i>
          </div>
        </div>
      </div>

      <h2>Corridas recentes</h2>
      <div v-if="!runs.length" class="panel muted">Nenhuma corrida registrada.</div>
      <div class="list">
        <div v-for="r in runs" :key="r.id" class="panel row spread">
          <div>
            <b>{{ r.name || 'Corrida' }}</b>
            <span class="badge" style="margin-left: 8px">{{ r.status === 'active' ? 'Em andamento' : sourceLabel[r.source] }}</span>
            <div class="muted">{{ when(r.started_at) }} - {{ km(r.distance_m) }} km - {{ clock(r.duration_s) }} - {{ runPace(r) }}/km</div>
          </div>
          <div class="row">
            <button v-if="r.status === 'active'" class="btn small" @click="finishRun(r)">Finalizar</button>
            <router-link class="btn small" :to="`/runs/${r.id}`">Ver replay</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
