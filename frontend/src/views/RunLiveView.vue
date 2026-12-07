<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import RunArena from '../components/RunArena.vue'
import RunHud from '../components/RunHud.vue'
import { api, type Run, type SegmentData, type Workout } from '../lib/api'
import { MAX_ACCURACY, stepDistance } from '../lib/geo'
import { km } from '../lib/format'
import { buildTrack } from '../lib/track'
import { kindColor } from '../theme'

const route = useRoute()
const router = useRouter()
const isFree = route.params.workoutId === 'free'

const phase = ref<'setup' | 'running' | 'finishing'>('setup')
const workout = ref<Workout | null>(null)
const goalKm = ref(5)
const simulate = ref(false)
const simMult = ref(20)
const error = ref('')

const distance = ref(0)
const elapsed = ref(0)
const paceNow = ref(0)

const segments = computed<SegmentData[]>(() =>
  workout.value ? workout.value.segments : [{ label: 'Corrida livre', distance_m: Math.max(500, goalKm.value * 1000), kind: 'steady' }],
)
const totalM = computed(() => segments.value.reduce((s, x) => s + x.distance_m, 0))
const track = computed(() => buildTrack(totalM.value, workout.value?.id ?? 11))
const reached = computed(() => phase.value === 'running' && distance.value >= totalM.value)

let run: Run | null = null
let pts: number[][] = []
let buffer: { lat: number; lon: number; t: number; acc?: number }[] = []
let samples: [number, number][] = []
let startedAt = 0
let simNow = 0
let watchId: number | null = null
let simTimer: number | null = null
let tickTimer: number | null = null
let flushTimer: number | null = null
let wakeLock: { release: () => Promise<void> } | null = null
let simPos = { lat: -20.3, lon: -40.3, heading: 0.6 }

const now = () => (simulate.value ? simNow : Date.now())

onMounted(async () => {
  if (isFree) return
  try {
    workout.value = await api<Workout>(`/workouts/${route.params.workoutId}`)
  } catch (e) {
    error.value = (e as Error).message
  }
})

function onFix(lat: number, lon: number, acc: number | undefined, t: number) {
  if (acc !== undefined && acc > MAX_ACCURACY) return
  const prev = pts.length ? pts[pts.length - 1] : null
  const step = stepDistance(prev, lat, lon, t)
  if (step === null) return
  pts.push([lat, lon, t])
  distance.value += step
  buffer.push({ lat, lon, t, acc })
}

function gpsError(err: GeolocationPositionError) {
  if (err.code === err.PERMISSION_DENIED) return 'Permissao de localizacao negada. Libere o GPS nas configuracoes do navegador.'
  if (err.code === err.POSITION_UNAVAILABLE) return 'Sem sinal de GPS no momento.'
  return 'O GPS demorou demais para responder.'
}

function startGps() {
  watchId = navigator.geolocation.watchPosition(
    (pos) => {
      error.value = ''
      onFix(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy, pos.timestamp)
    },
    (err) => (error.value = gpsError(err)),
    { enableHighAccuracy: true, maximumAge: 1000, timeout: 15000 },
  )
}

function startSim() {
  simNow = Date.now()
  startedAt = simNow
  onFix(simPos.lat, simPos.lon, 5, simNow)
  simTimer = window.setInterval(() => {
    const dtMs = 200 * simMult.value
    simNow += dtMs
    simPos.heading += (Math.random() - 0.5) * 0.08
    const m = 3.3 * (dtMs / 1000)
    simPos.lat += (Math.cos(simPos.heading) * m) / 111_320
    simPos.lon += (Math.sin(simPos.heading) * m) / (111_320 * Math.cos((simPos.lat * Math.PI) / 180))
    onFix(simPos.lat, simPos.lon, 5, simNow)
  }, 200)
}

function tick() {
  const t = now()
  elapsed.value = (t - startedAt) / 1000
  samples.push([elapsed.value, distance.value])
  while (samples.length > 2 && elapsed.value - samples[0][0] > 30) samples.shift()
  const first = samples[0]
  const dd = distance.value - first[1]
  const dt = elapsed.value - first[0]
  if (dt >= 6 && dd >= 8) {
    const p = (dt / dd) * 1000
    paceNow.value = paceNow.value ? paceNow.value + (p - paceNow.value) * 0.3 : p
  }
}

async function flush(all = false) {
  if (!run) return
  do {
    if (!buffer.length) return
    const batch = buffer.splice(0, 500)
    try {
      await api(`/runs/${run.id}/points`, { json: { points: batch } })
    } catch {
      buffer.unshift(...batch)
      return
    }
  } while (all && buffer.length)
}

async function start() {
  error.value = ''
  if (!simulate.value && (!('geolocation' in navigator) || !window.isSecureContext)) {
    error.value = 'O GPS do navegador so funciona em HTTPS (ou localhost). Use "Testar sem GPS" para ver como fica.'
    return
  }
  try {
    run = await api<Run>('/runs', { json: { workout_id: workout.value?.id ?? null, name: workout.value ? undefined : 'Corrida livre' } })
  } catch (e) {
    error.value = (e as Error).message
    return
  }
  pts = []
  buffer = []
  distance.value = 0
  startedAt = Date.now()
  phase.value = 'running'
  if (simulate.value) startSim()
  else startGps()
  tickTimer = window.setInterval(tick, 250)
  flushTimer = window.setInterval(() => flush(), 5000)
  try {
    const wl = (navigator as unknown as { wakeLock?: { request: (t: string) => Promise<{ release: () => Promise<void> }> } }).wakeLock
    wakeLock = (await wl?.request('screen')) ?? null
  } catch {
    /* sem wake lock, segue */
  }
}

function stopAll() {
  if (watchId !== null) navigator.geolocation.clearWatch(watchId)
  if (simTimer !== null) clearInterval(simTimer)
  if (tickTimer !== null) clearInterval(tickTimer)
  if (flushTimer !== null) clearInterval(flushTimer)
  watchId = simTimer = tickTimer = flushTimer = null
  wakeLock?.release().catch(() => undefined)
  wakeLock = null
}

async function finish() {
  if (!run) return
  phase.value = 'finishing'
  stopAll()
  try {
    await flush(true)
    await api(`/runs/${run.id}/finish`, { method: 'POST' })
    router.replace(`/runs/${run.id}`)
  } catch (e) {
    error.value = (e as Error).message
    phase.value = 'running'
  }
}

onBeforeUnmount(stopAll)
</script>

<template>
  <div class="live">
    <RunArena :track="track" :seed="workout?.id ?? 11" :segments="segments" :distance-m="distance" />

    <RunHud
      v-if="phase !== 'setup'"
      :title="workout?.name ?? 'Corrida livre'"
      :track="track"
      :segments="segments"
      :distance-m="distance"
      :elapsed-s="elapsed"
      :pace-sec-km="paceNow"
    />

    <div v-if="phase === 'setup'" class="setup panel">
      <div class="row spread">
        <h1>{{ workout?.name ?? 'Corrida livre' }}</h1>
        <router-link class="btn small" to="/">Voltar</router-link>
      </div>
      <div class="muted">Meta: {{ km(totalM) }} km</div>
      <div class="bar" style="margin: 12px 0">
        <i v-for="(s, i) in segments" :key="i" :style="{ width: (s.distance_m / totalM) * 100 + '%', background: kindColor[s.kind] }"></i>
      </div>
      <label v-if="isFree" class="field">
        Distancia da meta (km)
        <input v-model.number="goalKm" class="input" type="number" min="0.5" max="100" step="0.5" />
      </label>
      <label class="row sim">
        <input v-model="simulate" type="checkbox" />
        <span>Testar sem GPS (corredor simulado)</span>
        <select v-if="simulate" v-model.number="simMult" class="input mini">
          <option :value="5">5x</option>
          <option :value="20">20x</option>
          <option :value="60">60x</option>
        </select>
      </label>
      <div v-if="error" class="error">{{ error }}</div>
      <button class="btn primary big" @click="start">Iniciar corrida</button>
      <div class="muted">Deixe a tela ligada durante a corrida. O GPS precisa de permissao do navegador.</div>
    </div>

    <div v-else class="topbar">
      <div v-if="error" class="error pill">{{ error }}</div>
      <button class="btn danger" :disabled="phase === 'finishing'" @click="finish">Finalizar corrida</button>
    </div>

    <div v-if="reached" class="banner">
      <div>Meta concluida!</div>
      <button class="btn primary" @click="finish">Finalizar e ver replay</button>
    </div>
  </div>
</template>

<style scoped>
.live {
  position: fixed;
  inset: 0;
}
.setup {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: min(420px, calc(100% - 28px));
  display: grid;
  gap: 12px;
  background: color-mix(in srgb, var(--c-ground) 92%, transparent);
  backdrop-filter: blur(8px);
  z-index: 6;
}
.setup h1 {
  font-size: 22px;
}
.big {
  padding: 14px;
  font-size: 16px;
}
.sim {
  font-size: 14px;
}
.mini {
  width: 80px;
  padding: 6px 8px;
}
.topbar {
  position: absolute;
  top: 14px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  z-index: 5;
}
.pill {
  background: color-mix(in srgb, var(--c-ground) 90%, transparent);
  border: 1px solid var(--c-danger);
  padding: 6px 12px;
  border-radius: 10px;
  max-width: 80vw;
  text-align: center;
}
.banner {
  position: absolute;
  top: 38%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  display: grid;
  gap: 14px;
  z-index: 6;
}
.banner div {
  font-size: 34px;
  font-weight: 900;
  color: var(--c-done);
  text-shadow: 0 4px 24px rgba(0, 0, 0, 0.7);
}
@media (max-width: 640px) {
  .topbar {
    top: auto;
    bottom: 150px;
    left: auto;
    right: 14px;
    transform: none;
    align-items: flex-end;
  }
}
</style>
