import { reactive, watch } from 'vue'
import { api, type Found, type TonightOption } from './api'
import type { Action, Kind, Meal } from './changes'
import { active, here } from './session'
import { newId } from './week'

/** Something to choose between: from Tonight?, or added by hand. */
export interface Candidate { key: string; kind: Kind; title: string; recipe_id?: string | null; place_id?: string | null; stock_id?: string | null }

// For this tab and this household: a list being compared, not something to keep.
const KEY = 'miam.shortlist'
const saved = JSON.parse(sessionStorage.getItem(KEY) ?? 'null') as { household: string; list: Candidate[] } | null
export const shortlist = reactive({ household: saved?.household ?? '', list: saved?.list ?? ([] as Candidate[]) })
watch(shortlist, (s) => sessionStorage.setItem(KEY, JSON.stringify(s)))
watch(() => active.value?.id, (id) => { if (id && id !== shortlist.household) Object.assign(shortlist, { household: id, list: [] }) }, { immediate: true })

export const MAX = 10
export const isListed = (key: string) => shortlist.list.some((c) => c.key === key)
export function toggle(c: Candidate) {
  if (isListed(c.key)) shortlist.list = shortlist.list.filter((x) => x.key !== c.key)
  // The same name twice would make a vote unreadable.
  else if (shortlist.list.length < MAX && !shortlist.list.some((x) => x.title.toLowerCase() === c.title.toLowerCase())) shortlist.list.push(c)
}

/** A place or a public recipe we do not have yet has no id: it goes on the plan as words. */
export const asCandidate = ({ key, kind, title, recipe_id, place_id, stock_id }: TonightOption): Candidate => ({ key, kind: kind === 'public' || (kind === 'place' && !place_id) ? 'text' : kind, title, recipe_id, place_id, stock_id })

export function planned(c: Omit<Candidate, 'key'>, day: string, meal: Meal, servings?: number): Action {
  const gone = (c.kind === 'recipe' && !c.recipe_id) || (c.kind === 'place' && !c.place_id) // deleted since
  return {
    type: 'plan.add', entry: newId(), day, meal, kind: gone ? 'text' : c.kind, title: c.title,
    ...(c.recipe_id ? { recipe_id: c.recipe_id } : {}), ...(c.place_id ? { place_id: c.place_id } : {}),
    ...(c.kind === 'leftover' && c.stock_id ? { stock: c.stock_id } : {}), ...(c.kind === 'recipe' && servings ? { servings } : {}),
  }
}

/** Copies a public recipe among ours. The same one when it is there already. */
export const keepRecipe = async (id: string) => (await api<{ id: string }>('POST', here(`/public-recipes/${id}/keep`))).id

/** Saves a place known to OpenStreetMap among ours. */
export async function keepPlace(p: Omit<Found, 'distance' | 'open' | 'place_id' | 'kind' | 'city'>): Promise<string> {
  const { address } = await api<{ address: string }>('GET', here(`/places/address?lat=${p.lat}&lon=${p.lon}`))
  return (await api<{ id: string }>('POST', here('/places'), { name: p.name, osm_id: p.osm_id, lat: p.lat, lon: p.lon, address, cuisine: p.cuisine, phone: p.phone, website: p.website || null, opening_hours: p.opening_hours, siret: p.siret })).id
}
