import { computed, reactive } from 'vue'
import { api, ApiError, type Household, type Me } from './api'
import { i18n, setLanguage } from './i18n'

const ACTIVE = 'miam.household'

export const session = reactive({ me: null as Me | null, households: [] as Household[], activeId: localStorage.getItem(ACTIVE), ready: false })

/** The household on screen. Remembered per device, checked by the server on every call. */
export const active = computed(() => session.households.find((h) => h.id === session.activeId) ?? session.households[0] ?? null)

export function switchTo(id: string) {
  session.activeId = id
  localStorage.setItem(ACTIVE, id)
}

export async function refresh() {
  try {
    session.me = await api<Me>('GET', '/me')
    session.households = await api<Household[]>('GET', '/households')
    setLanguage(session.me.language)
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error
    session.me = null
    session.households = []
  }
  session.ready = true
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
