import type { SegmentKind } from '../theme'

export interface Segment {
  label: string
  distance_m: number
  kind: SegmentKind
}
