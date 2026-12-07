<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type SegmentData, type Workout } from '../lib/api'
import { km } from '../lib/format'
import { kindColor, kindLabel, type SegmentKind } from '../theme'

const route = useRoute()
const router = useRouter()
const id = computed(() => (route.params.id === undefined ? null : Number(route.params.id)))

const name = ref('')
const description = ref('')
const segments = ref<SegmentData[]>([{ label: 'Corrida', distance_m: 5000, kind: 'steady' }])
const error = ref('')
const busy = ref(false)

const kinds = Object.keys(kindLabel) as SegmentKind[]
const total = computed(() => segments.value.reduce((s, x) => s + (Number(x.distance_m) || 0), 0))

const templates: { name: string; segments: SegmentData[] }[] = [
  {
    name: 'Tiros 5 km',
    segments: [
      { label: 'Aquecimento', distance_m: 1000, kind: 'warmup' },
      { label: 'Tiro 1', distance_m: 800, kind: 'fast' },
      { label: 'Trote 1', distance_m: 400, kind: 'easy' },
      { label: 'Tiro 2', distance_m: 800, kind: 'fast' },
      { label: 'Trote 2', distance_m: 400, kind: 'easy' },
      { label: 'Tiro 3', distance_m: 800, kind: 'fast' },
      { label: 'Desaquecimento', distance_m: 800, kind: 'cooldown' },
    ],
  },
  {
    name: 'Longao 10 km',
    segments: [
      { label: 'Aquecimento', distance_m: 1500, kind: 'warmup' },
      { label: 'Ritmo constante', distance_m: 7000, kind: 'steady' },
      { label: 'Desaquecimento', distance_m: 1500, kind: 'cooldown' },
    ],
  },
  { name: 'Rodagem 5 km', segments: [{ label: 'Rodagem', distance_m: 5000, kind: 'easy' }] },
]

function applyTemplate(t: (typeof templates)[number]) {
  if (!name.value) name.value = t.name
  segments.value = t.segments.map((s) => ({ ...s }))
}

function addSegment() {
  segments.value.push({ label: `Etapa ${segments.value.length + 1}`, distance_m: 1000, kind: 'steady' })
}

function move(i: number, d: number) {
  const j = i + d
  if (j < 0 || j >= segments.value.length) return
  const list = segments.value
  ;[list[i], list[j]] = [list[j], list[i]]
}

onMounted(async () => {
  if (id.value === null) return
  try {
    const w = await api<Workout>(`/workouts/${id.value}`)
    name.value = w.name
    description.value = w.description ?? ''
    segments.value = w.segments
  } catch (e) {
    error.value = (e as Error).message
  }
})

async function save() {
  error.value = ''
  busy.value = true
  const body = {
    name: name.value.trim(),
    description: description.value.trim() || null,
    segments: segments.value.map((s) => ({ label: s.label.trim() || 'Etapa', distance_m: Number(s.distance_m), kind: s.kind })),
  }
  try {
    if (id.value === null) await api('/workouts', { json: body })
    else await api(`/workouts/${id.value}`, { method: 'PUT', json: body })
    router.replace('/')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="wrap">
      <div class="row spread">
        <h1>{{ id === null ? 'Novo treino' : 'Editar treino' }}</h1>
        <router-link class="btn small" to="/">Voltar</router-link>
      </div>

      <form class="list" style="margin-top: 14px" @submit.prevent="save">
        <label class="field">Nome<input v-model="name" class="input" required maxlength="120" /></label>
        <label class="field">Descricao (opcional)<input v-model="description" class="input" /></label>

        <div class="row">
          <span class="muted">Modelos:</span>
          <button v-for="t in templates" :key="t.name" type="button" class="btn small" @click="applyTemplate(t)">{{ t.name }}</button>
        </div>

        <h2 style="margin-top: 10px">Etapas - total {{ km(total) }} km</h2>
        <div class="bar">
          <i v-for="(s, i) in segments" :key="i" :style="{ width: (s.distance_m / (total || 1)) * 100 + '%', background: kindColor[s.kind] }"></i>
        </div>

        <div v-for="(s, i) in segments" :key="i" class="panel seg">
          <input v-model="s.label" class="input" placeholder="Nome da etapa" maxlength="60" />
          <select v-model="s.kind" class="input">
            <option v-for="k in kinds" :key="k" :value="k">{{ kindLabel[k] }}</option>
          </select>
          <div class="dist"><input v-model.number="s.distance_m" class="input" type="number" min="50" step="50" required /><span class="muted">m</span></div>
          <div class="row">
            <button type="button" class="btn small" :disabled="i === 0" @click="move(i, -1)">Subir</button>
            <button type="button" class="btn small" :disabled="i === segments.length - 1" @click="move(i, 1)">Descer</button>
            <button type="button" class="btn danger small" :disabled="segments.length === 1" @click="segments.splice(i, 1)">Remover</button>
          </div>
        </div>

        <div class="row">
          <button type="button" class="btn" @click="addSegment">Adicionar etapa</button>
        </div>

        <div v-if="error" class="error">{{ error }}</div>
        <div class="row">
          <button class="btn primary" :disabled="busy">Salvar treino</button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.seg {
  display: grid;
  grid-template-columns: 1.4fr 1fr 130px;
  gap: 10px;
  align-items: center;
}
.seg .row {
  grid-column: 1 / -1;
}
.dist {
  display: flex;
  gap: 6px;
  align-items: center;
}
@media (max-width: 640px) {
  .seg {
    grid-template-columns: 1fr;
  }
}
</style>
