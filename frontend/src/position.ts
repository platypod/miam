import { reactive } from 'vue'
import { i18n } from './i18n'

export interface Point { lat: number; lon: number }

// Kept for the tab only. Sent to Miam's own server to search around it, never stored there.
const KEY = 'miam.position'
export const position = reactive<{ at: Point | null; label: string }>(JSON.parse(sessionStorage.getItem(KEY) ?? '{"at":null,"label":""}'))

export function setPosition(at: Point, label = '') {
  Object.assign(position, { at: { lat: at.lat, lon: at.lon }, label })
  sessionStorage.setItem(KEY, JSON.stringify(position))
}

/** Asks the phone. Fails with 'position_refused' or 'position_unknown'. */
export function locate(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject('position_unknown')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => { setPosition({ lat: coords.latitude, lon: coords.longitude }); resolve() },
      (e) => reject(e.code === e.PERMISSION_DENIED ? 'position_refused' : 'position_unknown'),
      { timeout: 15_000, maximumAge: 60_000 },
    )
  })
}

/** When the phone already agreed: no question asked. */
export async function locateIfAllowed() {
  if (position.at) return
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
