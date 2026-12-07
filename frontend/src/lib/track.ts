// Percurso abstrato da corrida. O progresso real (metros corridos) vira posicao na pista.
export interface Pt {
  x: number
  y: number
}

export interface Track {
  pts: Pt[]
  cum: number[]
  length: number
  bounds: { minX: number; minY: number; maxX: number; maxY: number }
}

function rng(seed: number): () => number {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function seededRandom(seed: number): () => number {
  return rng(seed)
}

export function buildTrack(lengthM: number, seed = 1): Track {
  const r = rng(seed)
  const a2 = 0.1 + r() * 0.12
  const a3 = 0.1 + r() * 0.1
  const a5 = 0.05 + r() * 0.08
  const p2 = r() * Math.PI * 2
  const p3 = r() * Math.PI * 2
  const p5 = r() * Math.PI * 2
  const start = r() * Math.PI * 2
  const span = Math.PI * 1.82
  const n = 1600

  const raw: Pt[] = []
  for (let i = 0; i <= n; i++) {
    const th = (i / n) * span
    const rad = 1 + a2 * Math.sin(2 * th + p2) + a3 * Math.sin(3 * th + p3) + a5 * Math.sin(5 * th + p5)
    const ang = th + start
    raw.push({ x: Math.cos(ang) * rad, y: Math.sin(ang) * rad })
  }

  let len0 = 0
  for (let i = 1; i < raw.length; i++) {
    len0 += Math.hypot(raw[i].x - raw[i - 1].x, raw[i].y - raw[i - 1].y)
  }
  const k = lengthM / len0
  const pts = raw.map((p) => ({ x: p.x * k, y: p.y * k }))

  const cum: number[] = [0]
  for (let i = 1; i < pts.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y))
  }

  let minX = Infinity
  let minY = Infinity
  let maxX = -Infinity
  let maxY = -Infinity
  for (const p of pts) {
    minX = Math.min(minX, p.x)
    minY = Math.min(minY, p.y)
    maxX = Math.max(maxX, p.x)
    maxY = Math.max(maxY, p.y)
  }

  return { pts, cum, length: cum[cum.length - 1], bounds: { minX, minY, maxX, maxY } }
}

function locate(t: Track, d: number): number {
  let lo = 0
  let hi = t.cum.length - 1
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (t.cum[m] <= d) lo = m
    else hi = m
  }
  return lo
}

export function rawAt(t: Track, dist: number): Pt {
  const d = Math.max(0, Math.min(t.length, dist))
  const i = locate(t, d)
  const seg = t.cum[i + 1] - t.cum[i] || 1
  const f = (d - t.cum[i]) / seg
  return {
    x: t.pts[i].x + (t.pts[i + 1].x - t.pts[i].x) * f,
    y: t.pts[i].y + (t.pts[i + 1].y - t.pts[i].y) * f,
  }
}

export function pointAt(t: Track, dist: number): Pt & { angle: number } {
  const p = rawAt(t, dist)
  const a = rawAt(t, dist - 6)
  const b = rawAt(t, dist + 6)
  return { ...p, angle: Math.atan2(b.y - a.y, b.x - a.x) }
}

export function slicePts(t: Track, d0: number, d1: number): Pt[] {
  const out: Pt[] = [rawAt(t, d0)]
  for (let i = locate(t, d0) + 1; i < t.pts.length && t.cum[i] < d1; i++) {
    out.push(t.pts[i])
  }
  out.push(rawAt(t, d1))
  return out
}
