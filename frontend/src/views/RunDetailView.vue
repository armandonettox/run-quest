<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import RunArena from '../components/RunArena.vue'
import RunHud from '../components/RunHud.vue'
import { api, type RunDetail, type SegmentData } from '../lib/api'
import { cumulative } from '../lib/geo'
import { buildTrack } from '../lib/track'
import { useAuth } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const run = ref<RunDetail | null>(null)
const error = ref('')
const info = ref('')

const distance = ref(0)
const elapsed = ref(0)
const paceNow = ref(0)
const playing = ref(true)
const speed = ref(20)

const speeds = [1, 5, 20, 60, 120]

onMounted(async () => {
  try {
    run.value = await api<RunDetail>(`/runs/${route.params.id}`)
  } catch (e) {
    error.value = (e as Error).message
    return
  }
  const d = duration.value
  speed.value = speeds.find((s) => d / s <= 90) ?? 120
  raf = requestAnimationFrame(loop)
})

const timeline = computed(() => (run.value ? cumulative(run.value.points) : { pts: [], cum: [] }))

const duration = computed(() => {
  const t = timeline.value
  if (t.pts.length >= 2) return (t.pts[t.pts.length - 1][2] - t.pts[0][2]) / 1000
  return run.value?.duration_s || 1
})

const totalDistance = computed(() => {
  const t = timeline.value
  if (t.cum.length >= 2) return t.cum[t.cum.length - 1]
  return run.value?.distance_m || 0
})

const segments = computed<SegmentData[]>(() => {
  const r = run.value
  if (!r) return []
  if (r.workout) return r.workout.segments
  return [{ label: r.name || 'Corrida', distance_m: Math.max(100, totalDistance.value), kind: 'steady' }]
})
const trackLength = computed(() => segments.value.reduce((s, x) => s + x.distance_m, 0) || 100)
const track = computed(() => buildTrack(trackLength.value, run.value?.id ?? 3))

function distanceAt(sec: number): number {
  const t = timeline.value
  if (t.pts.length < 2) return Math.min(totalDistance.value, (sec / duration.value) * totalDistance.value)
  const target = t.pts[0][2] + sec * 1000
  let lo = 0
  let hi = t.pts.length - 1
  if (target >= t.pts[hi][2]) return t.cum[hi]
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (t.pts[m][2] <= target) lo = m
    else hi = m
  }
  const span = t.pts[hi][2] - t.pts[lo][2] || 1
  return t.cum[lo] + ((target - t.pts[lo][2]) / span) * (t.cum[hi] - t.cum[lo])
}

let raf = 0
let last = 0
function loop(ts: number) {
  const dt = last ? Math.min((ts - last) / 1000, 0.1) : 0
  last = ts
  if (playing.value && elapsed.value < duration.value) {
    elapsed.value = Math.min(duration.value, elapsed.value + dt * speed.value)
    distance.value = distanceAt(elapsed.value)
    const back = Math.max(0, elapsed.value - 25)
    const dd = distance.value - distanceAt(back)
    const p = dd > 1 ? ((elapsed.value - back) / dd) * 1000 : 0
    if (p) paceNow.value = paceNow.value ? paceNow.value + (p - paceNow.value) * 0.2 : p
  }
  raf = requestAnimationFrame(loop)
}
onBeforeUnmount(() => cancelAnimationFrame(raf))

const done = computed(() => elapsed.value >= duration.value)

function restart() {
  elapsed.value = 0
  distance.value = 0
  paceNow.value = 0
  playing.value = true
}

async function toStrava() {
  if (!run.value) return
  error.value = ''
  info.value = ''
  try {
    await api(`/strava/upload/${run.value.id}`, { method: 'POST' })
    info.value = 'Enviado ao Strava. Ele processa o arquivo em alguns instantes.'
  } catch (e) {
    error.value = (e as Error).message
  }
}

async function remove() {
  if (!run.value || !confirm('Apagar esta corrida?')) return
  await api(`/runs/${run.value.id}`, { method: 'DELETE' })
  router.replace('/')
}
</script>

<template>
  <div v-if="run" class="replay">
    <RunArena :track="track" :seed="run.id" :segments="segments" :distance-m="distance" />
    <RunHud
      :title="run.name || 'Corrida'"
      :track="track"
      :segments="segments"
      :distance-m="distance"
      :elapsed-s="elapsed"
      :pace-sec-km="paceNow"
    />
    <div class="controls">
      <router-link class="btn small" to="/">Voltar</router-link>
      <button class="btn small" @click="playing = !playing">{{ playing && !done ? 'Pausar' : 'Continuar' }}</button>
      <button class="btn small" @click="restart">Reiniciar</button>
      <button v-for="s in speeds" :key="s" class="btn small" :class="{ primary: speed === s }" @click="speed = s">{{ s }}x</button>
    </div>
    <div class="actions">
      <button v-if="auth.user?.strava_connected && !run.strava_id && run.points.length > 1" class="btn small" @click="toStrava">Enviar ao Strava</button>
      <button class="btn danger small" @click="remove">Apagar</button>
      <div v-if="info" class="ok">{{ info }}</div>
      <div v-if="error" class="error">{{ error }}</div>
    </div>
  </div>
  <div v-else class="page">
    <div class="wrap">
      <div v-if="error" class="error">{{ error }}</div>
      <div v-else class="muted">Carregando...</div>
      <router-link class="btn small" to="/">Voltar</router-link>
    </div>
  </div>
</template>

<style scoped>
.replay {
  position: fixed;
  inset: 0;
}
.controls {
  position: absolute;
  top: 14px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: center;
  z-index: 5;
  max-width: 52vw;
}
.actions {
  position: absolute;
  top: 100px;
  left: 14px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  z-index: 5;
  max-width: 300px;
}
@media (max-width: 640px) {
  .controls {
    top: auto;
    bottom: 150px;
    left: 14px;
    transform: none;
    max-width: calc(100% - 28px);
    justify-content: flex-start;
  }
  .actions {
    top: 140px;
  }
}
</style>
