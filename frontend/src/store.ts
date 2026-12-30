/**
 * What this phone keeps for offline use, under the account's name. Signing out erases it.
 * Pages (copies of what the server said) can be dropped at any time; unsent changes cannot.
 */
import { api, ApiError } from './api'

const ROOT = 'miam:'
let account = ''
const mine = (key: string) => `${ROOT}${account}:${key}`

const names = () => Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i)!).filter((k) => k.startsWith(ROOT))
function drop(test: (key: string) => boolean) { for (const key of names()) if (test(key)) localStorage.removeItem(key) }

/** Another person signed in on this device: nothing of the previous one stays. */
export function openStore(id: string) {
  account = id
  drop((key) => !key.startsWith(mine('')))
}
export function eraseStore() { drop(() => true) }

export function read<T>(key: string): T | null {
  try { return JSON.parse(localStorage.getItem(mine(key)) ?? 'null') as T | null } catch { return null }
}
export function write(key: string, value: unknown) {
  const text = JSON.stringify(value)
  try { localStorage.setItem(mine(key), text) } catch {
    drop((k) => k.startsWith(mine('page:'))) // full: copies of pages go first
    localStorage.setItem(mine(key), text)
  }
}
export const remove = (key: string) => localStorage.removeItem(mine(key))
export const keys = (prefix: string) => names().filter((k) => k.startsWith(mine(prefix))).map((k) => k.slice(mine('').length)).sort()

/** Reads from the server, or from the copy kept here when it cannot be reached (quickly). */
export async function cached<T>(path: string): Promise<T> {
  const key = `page:${path}`
  const copy = read<T>(key)
  try {
    const fresh = await api<T>('GET', path, undefined, copy ? 4000 : 20_000)
    try { write(key, fresh) } catch { /* no room: it still works online */ }
    return fresh
  } catch (e) {
    if (e instanceof ApiError && e.code === 'offline' && copy) return copy
    if (e instanceof ApiError && e.status === 404) remove(key)
    throw e
  }
}
