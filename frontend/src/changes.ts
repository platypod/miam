/** What a change does, applied on the phone before the server answers. Mirrors src/api/week.py. */

export type Meal = 'lunch' | 'dinner'
export type Kind = 'recipe' | 'leftover' | 'place' | 'text'
export interface Entry { id: string; day: string; meal: Meal; kind: Kind; recipe_id: string | null; place_id: string | null; title: string; servings: number | null; scalable: boolean; listed: boolean }
export interface Amount { quantity: number; unit: string | null }
export interface Item { id: string; name: string; food: string | null; aisle: string; done: boolean; amounts: Amount[]; meals: string[] }
export interface Week { entries: Entry[]; items: Item[] }

export type Action =
  | { type: 'item.add'; item: string; name: string }
  | { type: 'item.tick'; item: string; done: boolean }
  | { type: 'item.name'; item: string; name: string }
  | { type: 'item.delete'; item: string }
  | { type: 'item.clear'; items: string[] }
  | { type: 'plan.add'; entry: string; day: string; meal: Meal; kind: Kind; recipe_id?: string; place_id?: string; title: string; servings?: number }
  | { type: 'plan.edit'; entry: string; day: string; meal: Meal; title?: string; servings?: number }
  | { type: 'plan.delete'; entry: string }
export type Change = Action & { id: string }

function one({ entries, items }: Week, c: Change): Week {
  const item = (id: string, now: Partial<Item>) => ({ entries, items: items.map((i) => (i.id === id ? { ...i, ...now } : i)) })
  switch (c.type) {
    case 'item.add': return items.some((i) => i.id === c.item) ? { entries, items }
      : { entries, items: [...items, { id: c.item, name: c.name, food: null, aisle: 'other', done: false, amounts: [], meals: [] }] }
    case 'item.tick': return item(c.item, { done: c.done })
    case 'item.name': return item(c.item, { name: c.name })
    case 'item.delete': return { entries, items: items.filter((i) => i.id !== c.item) }
    case 'item.clear': return { entries, items: items.filter((i) => !(i.done && c.items.includes(i.id))) }
    case 'plan.add': return entries.some((e) => e.id === c.entry) ? { entries, items }
      : { items, entries: [...entries, { id: c.entry, day: c.day, meal: c.meal, kind: c.kind, recipe_id: c.recipe_id ?? null, place_id: c.place_id ?? null, title: c.title, servings: c.servings ?? null, scalable: c.servings !== undefined, listed: false }] }
    case 'plan.edit': return { items, entries: entries.map((e) => (e.id === c.entry
      ? { ...e, day: c.day, meal: c.meal, servings: c.servings ?? e.servings, title: e.recipe_id || e.place_id ? e.title : c.title ?? e.title } : e)) }
    case 'plan.delete': return { items, entries: entries.filter((e) => e.id !== c.entry) }
    default: return { entries, items } // written by a newer version of the app
  }
}
export const applyChanges = (week: Week, changes: Change[]): Week => changes.reduce(one, week)
