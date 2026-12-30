import { computed, onBeforeUnmount, onMounted, reactive, watch } from 'vue'
import { api, ApiError } from './api'
import { applyChanges, type Action, type Change, type Week } from './changes'
import { active, session, toLogin } from './session'
import { cached, keys, read, remove, write } from './store'

/**
 * The plan and the shopping list. The screen shows the last copy from the server plus the
 * changes not sent yet, so everything answers at once, with or without a network.
 * Each change is its own entry in the store: two tabs can never overwrite each other's.
 */
export const live = reactive({ household: '', copy: null as Week | null, waiting: [] as Change[], online: true, refused: false })
export const week = computed<Week | null>(() => (live.copy || live.waiting.length ? applyChanges(live.copy ?? { entries: [], items: [], stock: [] }, live.waiting) : null))

const changeKeys = (household = '') => keys(`change:${household}`)
const load = () => {
  const copy = read<Week>(`week:${live.household}`)
  live.copy = copy && { ...copy, stock: copy.stock ?? [] } // kept by a version without a stock
  live.waiting = changeKeys(`${live.household}:`).map((k) => read<Change>(k)).filter((c) => c !== null)
}
export const unsent = () => changeKeys().length

/** crypto.randomUUID() does not exist without HTTPS. */
export function newId(): string {
  const b = crypto.getRandomValues(new Uint8Array(16))
  b[6] = (b[6]! & 15) | 64
  b[8] = (b[8]! & 63) | 128
  return [...b].map((x, i) => ([4, 6, 8, 10].includes(i) ? '-' : '') + x.toString(16).padStart(2, '0')).join('')
}

let last = 0
export function change(...actions: Action[]) {
  for (const action of actions) {
    last = Math.max(last + 1, Date.now() * 100)
    write(`change:${live.household}:${last}`, { ...action, id: newId() })
  }
  load()
  void navigator.storage?.persist?.() // asks the phone not to clear it on its own
  void sync()
}

async function send(household: string) {
  const sent = changeKeys(`${household}:`).slice(0, 100)
  const changes = sent.map((k) => read<Change>(k)).filter((c) => c !== null)
  try {
    const { refused, ...state } = changes.length
      ? await api<Week & { refused: string[] }>('POST', `/h/${household}/week/sync`, { changes }, 15_000)
      : { ...(await api<Week>('GET', `/h/${household}/week`, undefined, 15_000)), refused: [] }
    write(`week:${household}`, state)
    sent.forEach(remove)
    if (refused.length) live.refused = true
    live.online = true
  } catch (e) {
    if (!(e instanceof ApiError)) throw e
    if (e.code === 'offline' || e.code === 'gate' || e.status >= 500) live.online = false
    else if (e.code === 'signed_out') return toLogin() // the changes wait for the next sign-in
    else if (e.status === 404) { // no longer a member
      sent.forEach(remove)
      remove(`week:${household}`)
    }
    throw e
  } finally {
    if (household === live.household) load()
  }
  if (changeKeys(`${household}:`).length) again = true
}

let running: Promise<void> | null = null
let again = false
/** Sends what waits, then reads. One at a time, so an old answer never replaces a newer one. */
export function sync(): Promise<void> {
  again = true
  running ??= (async () => {
    try {
      while (again) {
        again = false
        // Changes made in another household before switching must leave too.
        for (const other of new Set(changeKeys().map((k) => k.split(':')[1]!))) if (other !== live.household) await send(other)
        if (live.household) await send(live.household)
      }
      void keepRecipes()
    } catch { /* shown as "offline", tried again below */ } finally { running = null }
  })()
  return running
}

export const isoDay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
export const addDays = (day: string, n: number) => { const d = new Date(`${day}T12:00:00`); d.setDate(d.getDate() + n); return isoDay(d) }
export const today = () => isoDay(new Date())
/** A day without a time is that day, whatever the phone's time zone. */
export const asDate = (day: string) => new Date(`${day}T12:00:00`)

/** The coming two weeks' recipes, and what is needed to plan, so that they open offline. */
const kept = new Set<string>()
async function keepRecipes() {
  const { household } = live
  const soon = (live.copy?.entries ?? []).filter((e) => e.recipe_id && e.day >= today() && e.day <= addDays(today(), 14))
  const paths = ['/foods', `/h/${household}/recipes`, `/h/${household}/places`, ...new Set(soon.map((e) => `/h/${household}/recipes/${e.recipe_id}`))]
  for (const path of paths) {
    if (kept.has(path)) continue
    kept.add(path)
    try { await cached(path) } catch { kept.delete(path); return }
  }
}

let started = false
/** Once for the whole app: follows the household on screen and tries again by itself. */
export function start() {
  if (started) return
  started = true
  watch(() => (session.me ? active.value?.id ?? '' : ''), (id) => {
    live.household = id
    if (!id) return
    load()
    void sync()
  }, { immediate: true, flush: 'sync' })
  const retry = () => { if (document.visibilityState === 'visible' && live.household) void sync() }
  addEventListener('online', retry)
  addEventListener('offline', () => { live.online = false })
  document.addEventListener('visibilitychange', retry)
  addEventListener('storage', (e) => { if (e.key?.startsWith('miam:') && live.household) load() })
  setInterval(() => { if (!live.online || live.waiting.length) retry() }, 15_000)
}

/** For a page that shows the week or the list: hears at once what the others change. */
export function useLive() {
  let source: EventSource | undefined
  const open = () => {
    if (document.visibilityState !== 'visible') return source?.close()
    if (source && source.readyState !== EventSource.CLOSED) return
    source = new EventSource(`/api/h/${live.household}/week/events`)
    source.onmessage = () => void sync()
    source.onopen = () => void sync() // whatever happened while it was closed
  }
  // The browser would wait a few seconds before trying again by itself.
  const reopen = () => { source?.close(); open() }
  let timer = 0
  onMounted(() => { open(); addEventListener('online', reopen); document.addEventListener('visibilitychange', open); timer = window.setInterval(open, 15_000) })
  onBeforeUnmount(() => { source?.close(); removeEventListener('online', reopen); document.removeEventListener('visibilitychange', open); clearInterval(timer) })
}
