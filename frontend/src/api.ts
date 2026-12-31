import type { Look } from './look'

export interface Me { id: string; name: string; email: string | null; is_admin: boolean; language: 'fr' | 'en'; local: boolean; theme: Look['theme']; palette: Look['palette']; text_size: Look['text_size']; start_page: Look['start_page'] }
export interface AuthConfig { oidc: boolean; oidc_name: string; local: boolean; setup_required: boolean }
export interface Household { id: string; name: string; role: 'owner' | 'member'; home?: { lat: number; lon: number; label: string } | null }
export interface Member { id: string; name: string; role: 'owner' | 'member' }
export interface Linked { id: string; name: string }
export interface Invitation { id: string; kind: 'member' | 'link'; expires_at: string }
/** `days`: how long it keeps once bought. Null when it lasts. */
export interface Food { id: string; fr: string; en: string; aisle: string; days: number | null; months?: number[] | null }
export interface Ingredient {
  id: string; raw: string; status: 'read' | 'unread' | 'checked' | 'heading'; quantity: number | null; quantity_max: number | null
  unit: string | null; food: string | null; qty_start: number | null; qty_end: number | null
}
interface RecipeBase { title: string; source_url: string | null; servings: number | null; prep_minutes: number | null; cook_minutes: number | null; photo_id: string | null }
export interface RecipeSummary extends RecipeBase { id: string; tags: string[]; foods: string[]; seasonal?: string[]; shared_by: string | null }
export interface Draft extends RecipeBase { steps: string[] }
/** An estimate. The figures are null when too many lines (`missing`) could not be weighed. */
export interface Nutrition { servings: number | null; missing: string[]; kcal: number | null; protein: number | null; carbs: number | null; fat: number | null; fibre: number | null }
/** The last three can be absent from a copy kept by an older version. */
export interface Recipe extends Draft {
  id: string; notes: string; tags: string[]; ingredients: Ingredient[]; shared_by: string | null
  seasonal?: string[]; nutrition?: Nutrition | null; dishes?: { name: string; photo_id: string | null; rating: number | null; visited_on: string | null; place_id: string; place: string }[]
}
export interface MapSettings { tile_url: string; attribution: string }
export interface Address { label: string; lat: number; lon: number }
interface PlaceFacts { name: string; osm_id: string | null; lat: number | null; lon: number | null; cuisine: string[]; opening_hours: string }
export interface Found extends PlaceFacts { osm_id: string; lat: number; lon: number; kind: string; city: string; phone: string; website: string; siret: string; distance: number; open: boolean | null; maybe_closed: number[]; announced?: boolean; place_id: string | null }
export interface PlaceSummary extends PlaceFacts { id: string; address: string; status: 'to_try' | 'visited'; favourite: boolean; rating: number | null; tags: string[]; open: boolean | null; maybe_closed: number[]; announced?: boolean; shared_by: string | null; visits: number; last_visit: string | null; alert?: PlaceAlert | null; waiting?: string | null }
/** Days closed on top of the usual hours, both included. */
export interface ClosedDays { id: string; first_day: string; last_day: string }
/** What the place says on its own website. `sure`: given as data, not read in a sentence. */
export interface SiteNotice { id: string; first_day: string; last_day: string; quote: string; sure: boolean }
/** `years`: when it was closed at that time of the year. */
export interface ClosedGuess { first_day: string; last_day: string; years: number[] }
export interface PlaceAlert { kind: 'closed' | 'gone' | 'renamed'; date: string | null; name?: string; key: string }
export interface Business { siret: string; name: string; address: string; state: 'open' | 'closed' | 'unknown'; closed_on: string | null; same: boolean }
export interface Dish { id: string; name: string; rating: number | null; price: number | null; photo_id: string | null; recipe_id: string | null; recipe: string | null }
/** A dish with its score and note, outside of any visit. */
export interface Tasted { id: string; name: string; rating: number | null; notes: string; recipe_id: string | null; recipe: string | null }
export interface Visit { id: string; visited_on: string; people: string[]; total: number | null; notes: string; dishes: Dish[] }
export interface PlaceDraft extends PlaceFacts { address: string; phone: string; website: string | null; siret: string; source_url: string | null; place_id: string | null }
export interface Place extends Omit<PlaceSummary, 'visits' | 'last_visit'> { notes: string; phone: string; website: string | null; source_url: string | null; siret: string; week: { date: string; spans: string[][]; exceptional: boolean }[] | null; closed_days: ClosedDays[]; past_closed: ClosedDays[]; closed_guesses: ClosedGuess[]; site_notices: SiteNotice[]; site_hours: boolean; site_due: boolean; can_check: boolean; dishes: Tasted[]; visits: Visit[] }
export type PlaceDetails = Pick<Place, 'name' | 'address' | 'lat' | 'lon' | 'open' | 'week' | 'opening_hours' | 'phone' | 'website' | 'maybe_closed' | 'announced' | 'site_notices' | 'site_hours' | 'site_due'>
/** A place we have not saved. `place_id`: ours, when we have. */
export interface KnownPlace extends Omit<Found, 'distance'> { address: string; vegetarian: boolean | null; vegan: boolean | null; takeaway: boolean | null; week: Place['week']; closed_days: ClosedDays[]; past_closed: ClosedDays[]; closed_guesses: ClosedGuess[]; site_notices: SiteNotice[]; site_hours: boolean; site_due: boolean }
export interface ImportItem extends Omit<PlaceDraft, 'place_id'> { status: 'to_try' | 'visited' | null; favourite: boolean; rating: number | null; tags: string[]; notes: string; city?: string; guessed?: boolean; exists: boolean }
/** `filled` is false when nobody said anything yet: not the same as "no allergy". */
export interface Person { id: string; name: string; guest: boolean; filled: boolean; allergens: string[]; allergy_foods: string[]; diets: string[]; dislikes: string[]; likes: string[]; cuisines: string[] }
interface Cause { kind: 'allergen' | 'food' | 'diet'; what: string; because: string[] }
export interface Verdict { person: string; status: 'contains' | 'check' | 'not_found'; contains: Cause[]; check: Cause[]; unread: string[]; empty: boolean }
export type Warning = Verdict | { person: string; status: 'ask' }
export interface Reason { code: string; n?: number; foods?: string[]; people?: string[]; date?: string; metres?: number; cuisines?: string[]; portions?: number | null; frozen?: boolean; place?: string; years?: number[] }
export interface TonightOption {
  key: string; kind: 'recipe' | 'leftover' | 'place' | 'public'; home: boolean; title: string; public_id?: string; source?: string; recipe_id?: string | null; stock_id?: string; place_id?: string | null
  servings?: number | null; cuisine?: string[]; found?: Omit<Found, 'distance' | 'open' | 'place_id' | 'kind' | 'city'>; reasons: Reason[]; warnings: Warning[]
}
export interface Tonight { options: TonightOption[]; more: boolean; removed: Record<string, number> }
/** A recipe published elsewhere. `kept`: our copy of it. */
interface PublicBase { id: string; source: string; title: string; url: string; servings: number | null; prep_minutes: number | null; cook_minutes: number | null; tags: string[]; kept: string | null }
export interface PublicSummary extends PublicBase { reasons: Reason[]; warnings: Warning[] }
export interface PublicRecipe extends PublicBase { lines: string[]; steps: string[]; verdicts: Verdict[] }
export interface PublicFound { recipes: PublicSummary[]; count: number; removed: number; empty: boolean }
export type Mark = 'yes' | 'ok' | 'no'
interface Counted { id: string; title: string; yes: number; ok: number; no: number }
export interface VoteState { title: string; day: string; meal: 'lunch' | 'dinner'; closes_at: string; open: boolean; options: Counted[]; voters: string[]; leading: string[] }
export interface HouseVote extends VoteState { url: string; options: (Counted & { kind: 'recipe' | 'leftover' | 'place' | 'text'; recipe_id: string | null; place_id: string | null; stock_id: string | null })[] }
export interface VoteSummary { id: string; title: string; closes_at: string; open: boolean; voters: number }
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

export async function api<T = void>(method: string, path: string, body?: unknown, timeout?: number): Promise<T> {
  let response: Response
  // A photo or a form of files goes as it is; anything else is JSON.
  const raw = body instanceof Blob || body instanceof FormData
  try {
    response = await fetch(`/api${path}`, {
      method,
      redirect: 'manual',
      signal: timeout ? AbortSignal.timeout(timeout) : undefined,
      headers: { 'X-Miam': '1', ...(body === undefined || raw ? {} : { 'Content-Type': 'application/json' }) },
      body: body === undefined || raw ? (body as BodyInit | undefined) : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('offline', 0)
  }
  if (response.type === 'opaqueredirect') {
    throughGate()
    throw new ApiError('gate', 0)
  }
  const data = response.status === 204 ? undefined : await response.json().catch(() => null)
  // No server behind the proxy, a connection cut half-way, or a café's Wi-Fi page.
  if ([502, 503, 504].includes(response.status) || (response.ok && data === null)) throw new ApiError('offline', 0)
  if (!response.ok) {
    if (response.status === 401 && !data?.detail) {
      throughGate()
      throw new ApiError('gate', 0)
    }
    throw new ApiError(typeof data?.detail === 'string' ? data.detail : response.status === 422 ? 'invalid' : 'unknown', response.status)
  }
  return data as T
}
