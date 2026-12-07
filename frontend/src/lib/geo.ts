// Mesma regra do backend: ignora saltos de GPS e pontos imprecisos.
const EARTH_R = 6_371_000
export const MAX_SPEED = 12
export const MAX_ACCURACY = 50

export function haversine(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const rad = Math.PI / 180
  const dp = (lat2 - lat1) * rad
  const dl = (lon2 - lon1) * rad
  const a = Math.sin(dp / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dl / 2) ** 2
  return 2 * EARTH_R * Math.asin(Math.sqrt(a))
}

// Devolve a distancia em metros que o ponto novo acrescenta, ou null se o ponto deve ser ignorado.
export function stepDistance(prev: number[] | null, lat: number, lon: number, t: number): number | null {
  if (!prev) return 0
  const dt = (t - prev[2]) / 1000
  if (dt <= 0) return null
  const step = haversine(prev[0], prev[1], lat, lon)
  if (step / dt > MAX_SPEED) return null
  return step
}

// Distancia acumulada em cada ponto (mesmo tamanho da lista de pontos aceitos).
export function cumulative(points: number[][]): { pts: number[][]; cum: number[] } {
  const pts: number[][] = []
  const cum: number[] = []
  let total = 0
  for (const p of points) {
    const prev = pts.length ? pts[pts.length - 1] : null
    const step = stepDistance(prev, p[0], p[1], p[2])
    if (step === null) continue
    total += step
    pts.push(p)
    cum.push(total)
  }
  return { pts, cum }
}
