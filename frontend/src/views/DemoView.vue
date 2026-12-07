<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import RunArena from '../components/RunArena.vue'
import RunHud from '../components/RunHud.vue'
import { buildTrack } from '../lib/track'
import type { Segment } from '../lib/types'
import type { SegmentKind } from '../theme'

const segments: Segment[] = [
  { label: 'Aquecimento', distance_m: 1000, kind: 'warmup' },
  { label: 'Tiro 1', distance_m: 800, kind: 'fast' },
  { label: 'Trote 1', distance_m: 400, kind: 'easy' },
  { label: 'Tiro 2', distance_m: 800, kind: 'fast' },
  { label: 'Trote 2', distance_m: 400, kind: 'easy' },
  { label: 'Tiro 3', distance_m: 800, kind: 'fast' },
  { label: 'Desaquecimento', distance_m: 800, kind: 'cooldown' },
]
const total = segments.reduce((s, x) => s + x.distance_m, 0)
const track = buildTrack(total, 7)

// ritmo base de cada tipo de etapa, em segundos por km
const paceBase: Record<SegmentKind, number> = { warmup: 370, fast: 265, easy: 400, cooldown: 390, steady: 330 }

const distance = ref(0)
const elapsed = ref(0)
const paceNow = ref(0)
const running = ref(true)
const speedMult = ref(20)
const finished = computed(() => distance.value >= total)
const ghostM = computed(() => Math.min(total, (elapsed.value / 335) * 1000))

function kindAt(d: number): SegmentKind {
  let acc = 0
  for (const s of segments) {
    acc += s.distance_m
    if (d < acc) return s.kind
  }
  return segments[segments.length - 1].kind
}

let raf = 0
let last = 0
function loop(ts: number) {
  const dt = last ? Math.min((ts - last) / 1000, 0.1) : 0
  last = ts
  if (running.value && !finished.value) {
    const target = paceBase[kindAt(distance.value)] + Math.sin(elapsed.value / 40) * 8
    paceNow.value += (target - (paceNow.value || target)) * Math.min(1, dt * 4) || 0
    if (!paceNow.value) paceNow.value = target
    const simDt = dt * speedMult.value
    distance.value = Math.min(total, distance.value + (1000 / paceNow.value) * simDt)
    elapsed.value += simDt
  }
  raf = requestAnimationFrame(loop)
}

function restart() {
  distance.value = 0
  elapsed.value = 0
  paceNow.value = 0
  running.value = true
}

onMounted(() => {
  raf = requestAnimationFrame(loop)
})
onBeforeUnmount(() => cancelAnimationFrame(raf))
</script>

<template>
  <div class="demo">
    <RunArena :track="track" :seed="7" :segments="segments" :distance-m="distance" :ghost-m="ghostM" />
    <RunHud
      title="Treino de tiros 5 km (demo)"
      :track="track"
      :segments="segments"
      :distance-m="distance"
      :elapsed-s="elapsed"
      :pace-sec-km="paceNow"
      :ghost-m="ghostM"
    />
    <div class="controls">
      <button @click="running = !running">{{ running && !finished ? 'Pausar' : 'Continuar' }}</button>
      <button @click="restart">Reiniciar</button>
      <span class="sep"></span>
      <button v-for="m in [5, 20, 60]" :key="m" :class="{ on: speedMult === m }" @click="speedMult = m">{{ m }}x</button>
    </div>
    <div v-if="finished" class="banner">Treino concluido</div>
  </div>
</template>

<style scoped>
.demo {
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
  align-items: center;
  z-index: 5;
}
.controls button {
  background: color-mix(in srgb, var(--c-ground) 85%, transparent);
  color: var(--c-text);
  border: 1px solid var(--c-trackEdge);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.controls button.on {
  background: var(--c-done);
  color: var(--c-bg);
  border-color: var(--c-done);
}
.sep {
  width: 8px;
}
.banner {
  position: absolute;
  top: 40%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 34px;
  font-weight: 900;
  color: var(--c-done);
  text-shadow: 0 4px 24px rgba(0, 0, 0, 0.7);
  pointer-events: none;
}
@media (max-width: 640px) {
  .controls {
    top: auto;
    bottom: 150px;
    left: auto;
    right: 14px;
    transform: none;
  }
}
</style>
