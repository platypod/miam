export interface Me { id: string; name: string; email: string | null; is_admin: boolean; language: 'fr' | 'en'; local: boolean }
export interface AuthConfig { oidc: boolean; oidc_name: string; local: boolean; setup_required: boolean }
export interface Household { id: string; name: string; role: 'owner' | 'member' }
export interface Member { id: string; name: string; role: 'owner' | 'member' }
export interface Linked { id: string; name: string }
export interface Invitation { id: string; kind: 'member' | 'link'; expires_at: string }
export interface Food { id: string; fr: string; en: string }
export interface Ingredient {
  id: string; raw: string; status: 'read' | 'unread' | 'checked' | 'heading'; quantity: number | null; quantity_max: number | null
  unit: string | null; food: string | null; qty_start: number | null; qty_end: number | null
}
interface RecipeBase { title: string; source_url: string | null; servings: number | null; prep_minutes: number | null; cook_minutes: number | null }
export interface RecipeSummary extends RecipeBase { id: string; tags: string[]; foods: string[]; shared_by: string | null }
export interface Draft extends RecipeBase { steps: string[] }
export interface Recipe extends Draft { id: string; notes: string; tags: string[]; ingredients: Ingredient[]; shared_by: string | null }
export interface AdminAccount { id: string; name: string; email: string | null; is_admin: boolean; disabled: boolean; local: boolean }

/** `code` is a key under `errors` in i18n.ts. */
export class ApiError extends Error {
  constructor(readonly code: string, readonly status: number) { super(code) }
}

/**
 * An access gate in front of Miam (Authelia, for one) wants a login. Only a page load can go
 * through it, on an address the service worker leaves to the network.
 */
function throughGate(): void {
  const last = Number(sessionStorage.getItem('miam.gate') ?? 0)
  if (Date.now() - last < 20_000) return // it sent us back already: show the error instead
  sessionStorage.setItem('miam.gate', String(Date.now()))
  if (location.pathname !== '/join') sessionStorage.setItem('miam.next', location.pathname + location.search)
  location.assign('/api/auth/gate')
}

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      redirect: 'manual',
      headers: { 'X-Miam': '1', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('offline', 0)
  }
  if (response.type === 'opaqueredirect') {
    throughGate()
    throw new ApiError('gate', 0)
  }
  const data = response.status === 204 ? undefined : await response.json().catch(() => undefined)
  if (!response.ok) {
    if (response.status === 401 && !data?.detail) {
      throughGate()
      throw new ApiError('gate', 0)
    }
    throw new ApiError(typeof data?.detail === 'string' ? data.detail : response.status === 422 ? 'invalid' : 'unknown', response.status)
  }
  return data as T
}
