<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Application, Container, Graphics, Text } from 'pixi.js'
import { pointAt, rawAt, seededRandom, slicePts, type Track, type Pt } from '../lib/track'
import type { Segment } from '../lib/types'
import { hexNum, kindColor, palette } from '../theme'

const props = defineProps<{
  track: Track
  seed: number
  segments: Segment[]
  distanceM: number
  ghostM?: number | null
}>()

type Mode = 'follow' | 'overview' | 'free'

const PX = 3.2
const TRACK_W = 24
const host = ref<HTMLDivElement>()
const mode = ref<Mode>('follow')

let app: Application | null = null
let destroyed = false
let world: Container
let sceneC: Container
let doneG: Graphics
let trailG: Graphics
let fxG: Graphics
let ghostC: Container
let runnerC: Container
let runnerRing: Graphics
let runnerBody: Graphics
let runnerWedge: Graphics
let labels: Text[] = []

let camX = 0
let camY = 0
let scale = PX
let followScale = PX
let freeScale = PX
let heading = 0
let phase = 0
let lastD = 0
let smoothSpd = 0
let drawnD = -999
let trailAcc = 0
let clock = 0
let finished = false
const trail: { x: number; y: number; life: number }[] = []
const confetti: { x: number; y: number; vx: number; vy: number; life: number; color: number }[] = []

function drawPath(g: Graphics, pts: Pt[]) {
  g.moveTo(pts[0].x, pts[0].y)
  for (let i = 1; i < pts.length; i++) g.lineTo(pts[i].x, pts[i].y)
}

function addLabel(text: string, x: number, y: number, color: string = palette.text, size = 13) {
  const t = new Text({
    text,
    style: { fill: color, fontSize: size, fontWeight: '700', fontFamily: 'system-ui, sans-serif' },
  })
  t.anchor.set(0.5)
  t.position.set(x, y)
  sceneC.addChild(t)
  labels.push(t)
}

function gate(g: Graphics, d: number, color: number, width: number, extra = 3) {
  const p = pointAt(props.track, d)
  const nx = Math.cos(p.angle + Math.PI / 2)
  const ny = Math.sin(p.angle + Math.PI / 2)
  const half = TRACK_W / 2 + extra
  g.moveTo(p.x - nx * half, p.y - ny * half)
  g.lineTo(p.x + nx * half, p.y + ny * half)
  g.stroke({ width, color, alpha: 0.9, cap: 'round' })
}

function checker(g: Graphics, d: number) {
  const p = pointAt(props.track, d)
  const tx = Math.cos(p.angle)
  const ty = Math.sin(p.angle)
  const nx = -ty
  const ny = tx
  const s = 2.6
  const k = Math.floor(TRACK_W / s)
  for (let row = 0; row < 2; row++) {
    for (let i = 0; i < k; i++) {
      const cx = p.x + nx * (i - (k - 1) / 2) * s + tx * (row - 0.5) * s
      const cy = p.y + ny * (i - (k - 1) / 2) * s + ty * (row - 0.5) * s
      const h = s / 2
      g.poly([
        cx - tx * h - nx * h, cy - ty * h - ny * h,
        cx + tx * h - nx * h, cy + ty * h - ny * h,
        cx + tx * h + nx * h, cy + ty * h + ny * h,
        cx - tx * h + nx * h, cy - ty * h + ny * h,
      ]).fill((i + row) % 2 === 0 ? 0xffffff : 0x111111)
    }
  }
}

function buildScene() {
  if (!app) return
  const tr = props.track
  sceneC.removeChildren().forEach((c) => c.destroy({ children: true }))
  labels = []
  trail.length = 0
  confetti.length = 0
  finished = false

  const b = tr.bounds
  const margin = 420

  // chao com grade
  const ground = new Graphics()
  ground
    .rect(b.minX - margin, b.minY - margin, b.maxX - b.minX + margin * 2, b.maxY - b.minY + margin * 2)
    .fill(hexNum(palette.ground))
  const step = 40
  for (let x = Math.floor((b.minX - margin) / step) * step; x <= b.maxX + margin; x += step) {
    ground.moveTo(x, b.minY - margin).lineTo(x, b.maxY + margin)
  }
  for (let y = Math.floor((b.minY - margin) / step) * step; y <= b.maxY + margin; y += step) {
    ground.moveTo(b.minX - margin, y).lineTo(b.maxX + margin, y)
  }
  ground.stroke({ width: 0.5, color: hexNum(palette.grid), alpha: 0.8 })
  sceneC.addChild(ground)

  // arvores fora da pista
  const rnd = seededRandom(props.seed * 7919 + 13)
  const sample: Pt[] = []
  for (let i = 0; i < tr.pts.length; i += 8) sample.push(tr.pts[i])
  const trees = new Graphics()
  let placed = 0
  for (let attempt = 0; attempt < 1400 && placed < 520; attempt++) {
    const x = b.minX - margin + rnd() * (b.maxX - b.minX + margin * 2)
    const y = b.minY - margin + rnd() * (b.maxY - b.minY + margin * 2)
    let near = Infinity
    for (const s of sample) {
      const d = Math.hypot(s.x - x, s.y - y)
      if (d < near) near = d
      if (near < 38) break
    }
    if (near < 38) continue
    const r = 4 + rnd() * 5
    trees.circle(x + 1.4, y + 1.8, r).fill({ color: 0x000000, alpha: 0.3 })
    trees.circle(x, y, r).fill(hexNum(palette.tree))
    trees.circle(x - r * 0.25, y - r * 0.25, r * 0.55).fill(hexNum(palette.treeLight))
    placed++
  }
  sceneC.addChild(trees)

  // pista
  const base = new Graphics()
  drawPath(base, tr.pts)
  base.stroke({ width: TRACK_W + 6, color: hexNum(palette.trackEdge), cap: 'round', join: 'round' })
  drawPath(base, tr.pts)
  base.stroke({ width: TRACK_W, color: hexNum(palette.track), cap: 'round', join: 'round' })
  sceneC.addChild(base)

  // faixa central colorida por etapa (parte que falta, apagada)
  const lane = new Graphics()
  let acc = 0
  for (const seg of props.segments) {
    const pts = slicePts(tr, acc, Math.min(acc + seg.distance_m, tr.length))
    drawPath(lane, pts)
    lane.stroke({ width: 1.6, color: hexNum(kindColor[seg.kind]), alpha: 0.55, cap: 'butt' })
    acc += seg.distance_m
  }
  sceneC.addChild(lane)

  // camada do trecho ja percorrido
  doneG = new Graphics()
  sceneC.addChild(doneG)
  drawnD = -999

  // marcos
  const marks = new Graphics()
  const every = tr.length >= 3000 ? 1000 : 500
  for (let d = every; d < tr.length - 1; d += every) {
    gate(marks, d, hexNum(palette.text), 0.8, 2)
    const p = pointAt(tr, d)
    addLabel(`${d / 1000} km`, p.x + Math.cos(p.angle - Math.PI / 2) * (TRACK_W / 2 + 14), p.y + Math.sin(p.angle - Math.PI / 2) * (TRACK_W / 2 + 14), palette.muted, 12)
  }
  acc = 0
  props.segments.forEach((seg, i) => {
    if (i > 0) gate(marks, acc, hexNum(kindColor[seg.kind]), 2.2, 4)
    acc += seg.distance_m
  })
  checker(marks, 1.5)
  checker(marks, tr.length - 1.5)
  sceneC.addChild(marks)
  const s0 = pointAt(tr, 0)
  const s1 = pointAt(tr, tr.length)
  addLabel('LARGADA', s0.x + Math.cos(s0.angle - Math.PI / 2) * 30, s0.y + Math.sin(s0.angle - Math.PI / 2) * 30, palette.done, 13)
  addLabel('CHEGADA', s1.x + Math.cos(s1.angle - Math.PI / 2) * 30, s1.y + Math.sin(s1.angle - Math.PI / 2) * 30, palette.done, 13)

  trailG = new Graphics()
  sceneC.addChild(trailG)

  // fantasma
  ghostC = new Container()
  const gg = new Graphics()
  gg.circle(0, 0, 8).fill({ color: hexNum(palette.ghost), alpha: 0.55 })
  gg.circle(0, 0, 8).stroke({ width: 2, color: hexNum(palette.ghost), alpha: 0.9 })
  ghostC.addChild(gg)
  const gl = new Text({ text: 'Fantasma', style: { fill: palette.ghost, fontSize: 11, fontWeight: '600', fontFamily: 'system-ui, sans-serif' } })
  gl.anchor.set(0.5)
  gl.position.set(0, -20)
  ghostC.addChild(gl)
  sceneC.addChild(ghostC)

  // corredor
  runnerC = new Container()
  const shadow = new Graphics()
  shadow.ellipse(0, 6, 12, 6).fill({ color: 0x000000, alpha: 0.4 })
  runnerRing = new Graphics()
  runnerWedge = new Graphics()
  runnerBody = new Graphics()
  runnerC.addChild(shadow, runnerRing, runnerWedge, runnerBody)
  const rl = new Text({ text: 'Voce', style: { fill: palette.runner, fontSize: 12, fontWeight: '800', fontFamily: 'system-ui, sans-serif' } })
  rl.anchor.set(0.5)
  rl.position.set(0, -30)
  runnerC.addChild(rl)
  sceneC.addChild(runnerC)

  fxG = new Graphics()
  sceneC.addChild(fxG)

  const p = pointAt(tr, Math.max(0, Math.min(props.distanceM, tr.length)))
  camX = p.x
  camY = p.y
  heading = p.angle
  lastD = props.distanceM
}

function fitScale(w: number, h: number) {
  const b = props.track.bounds
  return Math.min(w / (b.maxX - b.minX + 260), h / (b.maxY - b.minY + 260))
}

function frame(dtMs: number) {
  if (!app) return
  const dt = Math.min(dtMs, 50) / 1000
  clock += dt
  const tr = props.track
  const d = Math.max(0, Math.min(props.distanceM, tr.length))
  const p = pointAt(tr, d)
  const w = app.screen.width
  const h = app.screen.height

  const moved = d - lastD
  lastD = d
  const spd = dt > 0 ? moved / dt : 0
  smoothSpd += (spd - smoothSpd) * Math.min(1, dt * 6)
  const moving = smoothSpd > 0.3

  let da = p.angle - heading
  while (da > Math.PI) da -= Math.PI * 2
  while (da < -Math.PI) da += Math.PI * 2
  heading += da * Math.min(1, dt * 8)
  if (moving) phase += dt * 2.8 * Math.PI * 2

  // trecho percorrido
  if (Math.abs(d - drawnD) > 0.4) {
    drawnD = d
    doneG.clear()
    if (d > 0.5) {
      const pts = slicePts(tr, 0, d)
      drawPath(doneG, pts)
      doneG.stroke({ width: TRACK_W + 12, color: hexNum(palette.done), alpha: 0.14, cap: 'round', join: 'round' })
      drawPath(doneG, pts)
      doneG.stroke({ width: TRACK_W - 4, color: hexNum(palette.done), alpha: 0.9, cap: 'round', join: 'round' })
    }
  }

  // rastro
  if (moved > 0) trailAcc += moved
  while (trailAcc > 1.2) {
    trailAcc -= 1.2
    trail.push({ x: p.x, y: p.y, life: 1 })
  }
  trailG.clear()
  for (let i = trail.length - 1; i >= 0; i--) {
    const t = trail[i]
    t.life -= dt * 0.9
    if (t.life <= 0) {
      trail.splice(i, 1)
      continue
    }
    trailG.circle(t.x, t.y, 1.2 + t.life * 2.2).fill({ color: hexNum(palette.done), alpha: t.life * 0.5 })
  }

  // camera
  const targetScale = mode.value === 'follow' ? followScale : mode.value === 'overview' ? fitScale(w, h) : freeScale
  const k = 1 - Math.exp(-dt * 4.5)
  scale += (targetScale - scale) * k
  if (mode.value === 'follow') {
    camX += (p.x - camX) * k
    camY += (p.y - camY) * k
  } else if (mode.value === 'overview') {
    const b = tr.bounds
    camX += ((b.minX + b.maxX) / 2 - camX) * k
    camY += ((b.minY + b.maxY) / 2 - camY) * k
  }
  world.scale.set(scale)
  world.position.set(w / 2 - camX * scale, h * (mode.value === 'follow' ? 0.55 : 0.5) - camY * scale)

  // rotulos com tamanho fixo na tela
  const inv = 1 / scale
  for (const t of labels) t.scale.set(inv)

  // corredor
  runnerC.position.set(p.x, p.y)
  runnerC.scale.set(inv)
  const bob = moving ? Math.abs(Math.sin(phase)) * 3 : 0
  runnerRing.clear()
  const pulse = 14 + Math.sin(clock * 3) * 2.5
  runnerRing.circle(0, -bob, pulse).stroke({ width: 2, color: hexNum(palette.runner), alpha: 0.45 })
  runnerWedge.clear()
  const cx = Math.cos(heading)
  const cy = Math.sin(heading)
  runnerWedge
    .poly([
      cx * 24, cy * 24 - bob,
      Math.cos(heading + 2.5) * 12, Math.sin(heading + 2.5) * 12 - bob,
      Math.cos(heading - 2.5) * 12, Math.sin(heading - 2.5) * 12 - bob,
    ])
    .fill({ color: hexNum(palette.runner), alpha: 0.85 })
  runnerBody.clear()
  runnerBody.circle(0, -bob, 9).fill(hexNum(palette.runner)).stroke({ width: 2.5, color: 0xffffff })
  runnerBody.circle(0, -bob, 3.2).fill(0x1a0f08)

  // fantasma
  if (props.ghostM != null) {
    const gp = pointAt(tr, Math.max(0, Math.min(props.ghostM, tr.length)))
    ghostC.visible = true
    ghostC.position.set(gp.x, gp.y)
    ghostC.scale.set(inv)
  } else {
    ghostC.visible = false
  }

  // chegada: confete
  if (!finished && d >= tr.length - 0.5) {
    finished = true
    const end = rawAt(tr, tr.length)
    const colors = [0xb6ff3b, 0xff8a3d, 0xff4d8d, 0x6ec1ff, 0xf5d547]
    for (let i = 0; i < 160; i++) {
      const a = Math.random() * Math.PI * 2
      const v = 20 + Math.random() * 70
      confetti.push({ x: end.x, y: end.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 25, life: 1.2 + Math.random(), color: colors[i % colors.length] })
    }
  }
  fxG.clear()
  for (let i = confetti.length - 1; i >= 0; i--) {
    const c = confetti[i]
    c.life -= dt
    if (c.life <= 0) {
      confetti.splice(i, 1)
      continue
    }
    c.vy += 60 * dt
    c.x += c.vx * dt
    c.y += c.vy * dt
    fxG.rect(c.x, c.y, 1.8, 1.1).fill({ color: c.color, alpha: Math.min(1, c.life) })
  }
}

function setMode(m: Mode) {
  if (m === 'free') freeScale = scale
  mode.value = m
}

let dragging = false
function onDown(e: PointerEvent) {
  dragging = true
  ;(e.target as HTMLElement).setPointerCapture?.(e.pointerId)
}
function onMove(e: PointerEvent) {
  if (!dragging) return
  if (Math.abs(e.movementX) + Math.abs(e.movementY) < 1) return
  if (mode.value !== 'free') setMode('free')
  camX -= e.movementX / scale
  camY -= e.movementY / scale
}
function onUp() {
  dragging = false
}
function onWheel(e: WheelEvent) {
  e.preventDefault()
  const f = Math.exp(-e.deltaY * 0.0015)
  if (mode.value === 'follow') followScale = Math.max(1.2, Math.min(9, followScale * f))
  else {
    if (mode.value === 'overview') setMode('free')
    freeScale = Math.max(0.12, Math.min(9, freeScale * f))
  }
}

onMounted(async () => {
  const a = new Application()
  await a.init({
    background: hexNum(palette.bg),
    resizeTo: host.value!,
    antialias: true,
    resolution: window.devicePixelRatio || 1,
    autoDensity: true,
  })
  if (destroyed) {
    a.destroy(true, { children: true })
    return
  }
  app = a
  host.value!.appendChild(a.canvas)
  a.canvas.style.touchAction = 'none'
  a.canvas.addEventListener('pointerdown', onDown)
  a.canvas.addEventListener('pointermove', onMove)
  a.canvas.addEventListener('pointerup', onUp)
  a.canvas.addEventListener('pointercancel', onUp)
  a.canvas.addEventListener('wheel', onWheel, { passive: false })
  world = new Container()
  sceneC = new Container()
  world.addChild(sceneC)
  a.stage.addChild(world)
  buildScene()
  a.ticker.add((t) => frame(t.deltaMS))
})

watch(
  () => [props.track, props.segments],
  () => buildScene(),
)

onBeforeUnmount(() => {
  destroyed = true
  if (app) {
    app.destroy(true, { children: true })
    app = null
  }
})
</script>

<template>
  <div class="arena">
    <div ref="host" class="canvas-host"></div>
    <div class="vignette"></div>
    <div class="cam">
      <button :class="{ on: mode === 'follow' }" @click="setMode('follow')">Seguir</button>
      <button :class="{ on: mode === 'overview' }" @click="setMode('overview')">Percurso</button>
    </div>
  </div>
</template>

<style scoped>
.arena {
  position: absolute;
  inset: 0;
  overflow: hidden;
}
.canvas-host {
  position: absolute;
  inset: 0;
}
.vignette {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(ellipse at center, transparent 55%, rgba(0, 0, 0, 0.55) 100%);
}
.cam {
  position: absolute;
  right: 14px;
  bottom: 132px;
  display: flex;
  gap: 6px;
}
.cam button {
  background: color-mix(in srgb, var(--c-ground) 85%, transparent);
  color: var(--c-muted);
  border: 1px solid var(--c-trackEdge);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.cam button.on {
  color: var(--c-bg);
  background: var(--c-done);
  border-color: var(--c-done);
}
</style>
