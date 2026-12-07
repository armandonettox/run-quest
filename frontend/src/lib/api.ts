import type { SegmentKind } from '../theme'

const TOKEN_KEY = 'rq_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

interface Options {
  method?: string
  json?: unknown
  form?: Record<string, string>
  body?: FormData
}

export async function api<T = unknown>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  let body: BodyInit | undefined
  if (opts.json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(opts.json)
  } else if (opts.form) {
    body = new URLSearchParams(opts.form)
  } else if (opts.body) {
    body = opts.body
  }
  const res = await fetch(`/api${path}`, { method: opts.method ?? (body ? 'POST' : 'GET'), headers, body })
  if (res.status === 401 && token && !path.startsWith('/auth/login')) {
    setToken(null)
    if (location.pathname !== '/login') location.href = '/login'
  }
  if (!res.ok) {
    let msg = res.statusText
    try {
      const data = await res.json()
      if (typeof data.detail === 'string') msg = data.detail
      else if (Array.isArray(data.detail)) msg = 'Dados invalidos: confira os campos'
    } catch {
      /* resposta sem corpo */
    }
    throw new ApiError(res.status, msg)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export interface User {
  id: number
  username: string
  is_admin: boolean
  strava_connected: boolean
}

export interface SegmentData {
  label: string
  distance_m: number
  kind: SegmentKind
}

export interface Workout {
  id: number
  name: string
  description: string | null
  segments: SegmentData[]
  total_m: number
}

export interface Run {
  id: number
  workout_id: number | null
  name: string | null
  status: 'active' | 'finished'
  source: 'live' | 'file' | 'strava'
  started_at: string
  ended_at: string | null
  distance_m: number
  duration_s: number
  strava_id: number | null
}

export interface RunDetail extends Run {
  points: number[][]
  workout: Workout | null
}
