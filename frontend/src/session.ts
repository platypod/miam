import { computed, reactive } from 'vue'
import { api, ApiError, type Household, type Me } from './api'
import { i18n, setLanguage } from './i18n'
import { forgetLook, useLook } from './look'
import { eraseStore, openStore } from './store'

const ACTIVE = 'miam.household'

export const session = reactive({ me: null as Me | null, households: [] as Household[], activeId: localStorage.getItem(ACTIVE), ready: false })

/** The household on screen. Remembered per device, checked by the server on every call. */
export const active = computed(() => session.households.find((h) => h.id === session.activeId) ?? session.households[0] ?? null)

export function switchTo(id: string) {
  session.activeId = id
  localStorage.setItem(ACTIVE, id)
}

// Lets the app open without a network. Only names: the cookie alone gives access.
const COPY = 'miam.session'
interface Copy { me: Me; households: Household[] }

function use({ me, households }: Copy) {
  Object.assign(session, { me, households, ready: true })
  openStore(me.id)
  setLanguage(me.language)
}

async function ask() {
  try {
    const [me, households] = await Promise.all([api<Me>('GET', '/me', undefined, 20_000), api<Household[]>('GET', '/households', undefined, 20_000)])
    use({ me, households })
    useLook(me)
    localStorage.setItem(COPY, JSON.stringify({ me, households }))
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error
    localStorage.removeItem(COPY)
    if (session.ready && session.me) return toLogin() // the copy was on screen already
    Object.assign(session, { me: null, households: [], ready: true })
  }
}

/** The server decides. When it is out of reach or slow, the last copy opens the app meanwhile. */
export async function refresh() {
  let copy: Copy | null = null
  try { copy = JSON.parse(localStorage.getItem(COPY) ?? 'null') } catch { /* unreadable: as if absent */ }
  const answer = ask()
  if (!copy || session.ready) return answer
  const slow = new Promise<'slow'>((resolve) => setTimeout(resolve, 2500, 'slow'))
  const got = await Promise.race([answer.catch((e: unknown) => { if (e instanceof ApiError && e.code === 'offline') return 'slow' as const; throw e }), slow])
  if (got === 'slow' && !session.ready) use(copy)
}

/** Leaves nothing of the account on this device. */
export function forget() {
  localStorage.removeItem(COPY)
  forgetLook()
  eraseStore()
}

/** A real page load, so nothing of the account stays in memory. */
export const toLogin = () => location.replace('/login')

/** Path inside the active household. */
export const here = (path = '') => `/h/${active.value!.id}${path}`

export function message(error: unknown): string {
  const { t, te } = i18n.global
  const key = `errors.${error instanceof ApiError ? error.code : 'unknown'}`
  return te(key) ? t(key) : t('errors.unknown')
}
