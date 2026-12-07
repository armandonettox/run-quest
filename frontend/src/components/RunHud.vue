<script setup lang="ts">
import { computed } from 'vue'
import type { Segment } from '../lib/types'
import { kindColor, kindLabel } from '../theme'
import { clock, km, pace } from '../lib/format'
import { pointAt, type Track } from '../lib/track'

const props = defineProps<{
  title: string
  track: Track
  segments: Segment[]
  distanceM: number
  elapsedS: number
  paceSecKm: number
  ghostM?: number | null
}>()

const total = computed(() => props.track.length)
const done = computed(() => Math.min(props.distanceM, total.value))
const left = computed(() => Math.max(0, total.value - done.value))
const pct = computed(() => (done.value / total.value) * 100)

const current = computed(() => {
  let acc = 0
  for (let i = 0; i < props.segments.length; i++) {
    const s = props.segments[i]
    if (done.value < acc + s.distance_m || i === props.segments.length - 1) {
      return { seg: s, index: i, inside: Math.min(1, (done.value - acc) / s.distance_m), leftInSeg: Math.max(0, acc + s.distance_m - done.value) }
    }
    acc += s.distance_m
  }
  return null
})

const bars = computed(() => {
  return props.segments.map((s) => ({ w: (s.distance_m / total.value) * 100, color: kindColor[s.kind], label: s.label }))
})

const ghostDelta = computed(() => (props.ghostM == null ? null : done.value - props.ghostM))

const ringLen = 2 * Math.PI * 34
const ringOff = computed(() => ringLen * (1 - pct.value / 100))

const mini = computed(() => {
  const t = props.track
  const b = t.bounds
  const w = b.maxX - b.minX
  const h = b.maxY - b.minY
  const s = 120 / Math.max(w, h)
  const ox = (140 - w * s) / 2
  const oy = (140 - h * s) / 2
  const map = (x: number, y: number) => `${(ox + (x - b.minX) * s).toFixed(1)},${(oy + (y - b.minY) * s).toFixed(1)}`
  const step = Math.max(1, Math.floor(t.pts.length / 220))
  const all: string[] = []
  const dn: string[] = []
  for (let i = 0; i < t.pts.length; i += step) {
    all.push(map(t.pts[i].x, t.pts[i].y))
    if (t.cum[i] <= done.value) dn.push(map(t.pts[i].x, t.pts[i].y))
  }
  const r = pointAt(t, done.value)
  const [rx, ry] = map(r.x, r.y).split(',')
  return { all: all.join(' '), done: dn.join(' '), rx, ry }
})
</script>

<template>
  <div class="hud">
    <div class="card top-left">
      <div class="title">{{ title }}</div>
      <div v-if="current" class="seg">
        <span class="chip" :style="{ background: kindColor[current.seg.kind] }"></span>
        <b>{{ current.seg.label }}</b>
        <span class="muted">{{ current.seg.label === kindLabel[current.seg.kind] ? '' : kindLabel[current.seg.kind] + ' - ' }}faltam {{ Math.round(current.leftInSeg) }} m</span>
      </div>
      <div v-if="current" class="segbar"><i :style="{ width: current.inside * 100 + '%', background: kindColor[current.seg.kind] }"></i></div>
    </div>

    <div class="card top-right">
      <svg viewBox="0 0 80 80" class="ring">
        <circle cx="40" cy="40" r="34" class="ring-bg" />
        <circle cx="40" cy="40" r="34" class="ring-fg" :stroke-dasharray="ringLen" :stroke-dashoffset="ringOff" transform="rotate(-90 40 40)" />
        <text x="40" y="46" text-anchor="middle" class="ring-t">{{ Math.floor(pct) }}%</text>
      </svg>
      <div class="stats">
        <div><span class="muted">Ritmo</span><b>{{ pace(paceSecKm) }}<small>/km</small></b></div>
        <div><span class="muted">Tempo</span><b>{{ clock(elapsedS) }}</b></div>
        <div v-if="ghostDelta !== null">
          <span class="muted">Fantasma</span>
          <b :class="ghostDelta >= 0 ? 'ahead' : 'behind'">{{ ghostDelta >= 0 ? '+' : '-' }}{{ Math.abs(Math.round(ghostDelta)) }} m</b>
        </div>
      </div>
    </div>

    <div class="card minimap">
      <svg viewBox="0 0 140 140">
        <polyline :points="mini.all" class="m-all" />
        <polyline :points="mini.done" class="m-done" />
        <circle :cx="mini.rx" :cy="mini.ry" r="4.5" class="m-dot" />
      </svg>
    </div>

    <div class="card bottom">
      <div class="numbers">
        <div><span class="muted">JA FOI</span><b class="big done-n">{{ km(done) }}<small> km</small></b></div>
        <div class="center"><span class="muted">TOTAL</span><b>{{ km(total) }}<small> km</small></b></div>
        <div class="right"><span class="muted">FALTA</span><b class="big left-n">{{ km(left) }}<small> km</small></b></div>
      </div>
      <div class="track">
        <div class="pieces">
          <i v-for="(b, i) in bars" :key="i" :style="{ width: b.w + '%', background: b.color }" :title="b.label"></i>
        </div>
        <div class="fill" :style="{ width: pct + '%' }"></div>
        <div class="dot" :style="{ left: pct + '%' }"></div>
        <div v-if="ghostM != null" class="gdot" :style="{ left: Math.min(100, (ghostM / total) * 100) + '%' }"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.hud {
  position: absolute;
  inset: 0;
  pointer-events: none;
  color: var(--c-text);
}
.card {
  position: absolute;
  background: color-mix(in srgb, var(--c-ground) 84%, transparent);
  border: 1px solid var(--c-trackEdge);
  border-radius: 14px;
  padding: 12px 14px;
  backdrop-filter: blur(6px);
}
.muted {
  color: var(--c-muted);
  font-size: 12px;
}
.top-left {
  top: 14px;
  left: 14px;
  min-width: 230px;
}
.title {
  font-weight: 800;
  font-size: 15px;
  margin-bottom: 8px;
}
.seg {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 14px;
}
.chip {
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
.segbar {
  height: 5px;
  border-radius: 3px;
  background: var(--c-track);
  margin-top: 8px;
  overflow: hidden;
}
.segbar i {
  display: block;
  height: 100%;
  transition: width 0.1s linear;
}
.top-right {
  top: 14px;
  right: 14px;
  display: flex;
  gap: 12px;
  align-items: center;
}
.ring {
  width: 74px;
  height: 74px;
}
.ring-bg {
  fill: none;
  stroke: var(--c-track);
  stroke-width: 7;
}
.ring-fg {
  fill: none;
  stroke: var(--c-done);
  stroke-width: 7;
  stroke-linecap: round;
}
.ring-t {
  fill: var(--c-text);
  font-size: 16px;
  font-weight: 800;
}
.stats {
  display: grid;
  gap: 6px;
}
.stats div {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: baseline;
}
.stats b {
  font-size: 16px;
  font-variant-numeric: tabular-nums;
}
small {
  font-size: 11px;
  color: var(--c-muted);
  font-weight: 600;
}
.ahead {
  color: var(--c-done);
}
.behind {
  color: var(--c-danger);
}
.minimap {
  left: 14px;
  bottom: 132px;
  padding: 4px;
  width: 140px;
  height: 140px;
}
.minimap svg {
  width: 100%;
  height: 100%;
  display: block;
}
.m-all {
  fill: none;
  stroke: var(--c-remaining);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.m-done {
  fill: none;
  stroke: var(--c-done);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.m-dot {
  fill: var(--c-runner);
  stroke: #fff;
  stroke-width: 1.5;
}
.bottom {
  left: 14px;
  right: 14px;
  bottom: 14px;
  padding: 10px 16px 14px;
}
.numbers {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 8px;
}
.numbers b {
  display: block;
  font-variant-numeric: tabular-nums;
  font-size: 18px;
}
.numbers .big {
  font-size: 30px;
  line-height: 1.05;
}
.numbers .center {
  text-align: center;
}
.numbers .right {
  text-align: right;
}
.done-n {
  color: var(--c-done);
}
.left-n {
  color: var(--c-text);
}
.track {
  position: relative;
  height: 14px;
  border-radius: 8px;
  background: var(--c-track);
  overflow: visible;
}
.pieces {
  position: absolute;
  inset: 0;
  display: flex;
  border-radius: 8px;
  overflow: hidden;
  opacity: 0.35;
}
.pieces i {
  display: block;
  height: 100%;
  border-right: 2px solid var(--c-bg);
}
.fill {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  border-radius: 8px;
  background: var(--c-done);
  box-shadow: 0 0 14px color-mix(in srgb, var(--c-done) 70%, transparent);
}
.dot {
  position: absolute;
  top: 50%;
  width: 22px;
  height: 22px;
  margin: -11px 0 0 -11px;
  border-radius: 50%;
  background: var(--c-runner);
  border: 3px solid #fff;
}
.gdot {
  position: absolute;
  top: 50%;
  width: 14px;
  height: 14px;
  margin: -7px 0 0 -7px;
  border-radius: 50%;
  background: var(--c-ghost);
  border: 2px solid #fff;
  opacity: 0.8;
}
@media (max-width: 640px) {
  .top-left {
    min-width: 0;
    right: 14px;
    top: 100px;
  }
  .minimap {
    display: none;
  }
  .numbers .big {
    font-size: 24px;
  }
}
</style>
