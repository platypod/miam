import { computed, reactive } from 'vue'
import { i18n } from './i18n'
import { active } from './session'

export interface Point { lat: number; lon: number }

// Kept for the tab only. Sent to Miam's own server to search around it, never stored there.
const KEY = 'miam.position'
const own = reactive<{ at: Point | null; label: string }>(JSON.parse(sessionStorage.getItem(KEY) ?? '{"at":null,"label":""}'))
const home = computed(() => active.value?.home ?? null)
/** Where to search around: the phone or the address just chosen (`own`), else the household. */
export const position = reactive({
  own: computed(() => own.at !== null),
  at: computed<Point | null>(() => own.at ?? (home.value && { lat: home.value.lat, lon: home.value.lon })),
  label: computed(() => (own.at ? own.label : home.value?.label ?? '')),
})

export function setPosition(at: Point, label = '') {
  Object.assign(own, { at: { lat: at.lat, lon: at.lon }, label })
  sessionStorage.setItem(KEY, JSON.stringify(own))
}
/** Back to the household. */
export function forgetPosition() {
  Object.assign(own, { at: null, label: '' })
  sessionStorage.removeItem(KEY)
}

/** Asks the phone. Fails with 'position_refused' or 'position_unknown'. */
export function ask(): Promise<Point> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject('position_unknown')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({ lat: coords.latitude, lon: coords.longitude }),
      (e) => reject(e.code === e.PERMISSION_DENIED ? 'position_refused' : 'position_unknown'),
      { timeout: 15_000, maximumAge: 60_000 },
    )
  })
}

export const locate = async () => setPosition(await ask())

/** When the phone already agreed: no question asked. */
export async function locateIfAllowed() {
  if (own.at) return
  const allowed = await navigator.permissions?.query({ name: 'geolocation' }).catch(() => null)
  if (allowed?.state === 'granted') await locate().catch(() => {})
}

/** Metres. */
export function distance(a: Point, b: Point): number {
  const rad = Math.PI / 180
  const h = Math.sin(((b.lat - a.lat) * rad) / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(((b.lon - a.lon) * rad) / 2) ** 2
  return 12_742_000 * Math.asin(Math.sqrt(Math.min(1, h)))
}
export const showDistance = (m: number) => {
  if (m < 950) return `${Math.max(10, Math.round(m / 10) * 10)} m`
  return `${(m / 1000).toLocaleString(i18n.global.locale.value, { maximumFractionDigits: m < 9500 ? 1 : 0 })} km`
}
