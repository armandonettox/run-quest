// Paleta provisoria do run-quest. Todas as cores do app vem daqui.
// Aguardando aprovacao do Armando (regra 1 do AGENTS pessoal).
export const palette = {
  bg: '#0A1210',
  ground: '#0F1C17',
  grid: '#172A22',
  track: '#1B2A24',
  trackEdge: '#2C4338',
  remaining: '#3D5A4C',
  done: '#B6FF3B',
  runner: '#FF8A3D',
  ghost: '#9AB4D1',
  text: '#E8F1EC',
  muted: '#8BA597',
  tree: '#14352A',
  treeLight: '#1D4D39',
  danger: '#FF5A4E',
} as const

export type SegmentKind = 'warmup' | 'fast' | 'easy' | 'cooldown' | 'steady'

export const kindColor: Record<SegmentKind, string> = {
  warmup: '#F5D547',
  fast: '#FF4D8D',
  easy: '#4FD1A5',
  cooldown: '#8F7CFF',
  steady: '#6EC1FF',
}

export const kindLabel: Record<SegmentKind, string> = {
  warmup: 'Aquecimento',
  fast: 'Tiro forte',
  easy: 'Trote leve',
  cooldown: 'Desaquecimento',
  steady: 'Ritmo constante',
}

export function hexNum(hex: string): number {
  return parseInt(hex.replace('#', ''), 16)
}

export function applyTheme(): void {
  const root = document.documentElement
  for (const [name, value] of Object.entries(palette)) {
    root.style.setProperty(`--c-${name}`, value)
  }
  for (const [name, value] of Object.entries(kindColor)) {
    root.style.setProperty(`--k-${name}`, value)
  }
}
