/** What a change does, applied on the phone before the server answers. Mirrors src/api/week.py. */

export type Meal = 'lunch' | 'dinner'
export type Kind = 'recipe' | 'leftover' | 'place' | 'text'
export interface Entry { id: string; day: string; meal: Meal; kind: Kind; recipe_id: string | null; place_id: string | null; title: string; servings: number | null; scalable: boolean; listed: boolean; cooked: boolean; stock_id: string | null; closed?: boolean; maybe_closed?: number[]; announced?: boolean }
export interface Amount { quantity: number; unit: string | null }
export interface Item { id: string; name: string; food: string | null; aisle: string; done: boolean; amounts: Amount[]; meals: string[] }
export type Place = 'fridge' | 'freezer' | 'pantry'
export interface Stock { id: string; name: string; food: string | null; place: Place; quantity: number | null; unit: string | null; expires_on: string | null; estimated: boolean; thawed: boolean; leftover: boolean; recipe_id: string | null; portions: number | null }
/** Something this household buys. An empty name is the food's own. */
export interface Usual { key: string; name: string; food: string | null }
/** `usual` is absent from a copy kept by an older version. */
export interface Week { entries: Entry[]; items: Item[]; stock: Stock[]; usual?: Usual[] }
type StockFields = Partial<Pick<Stock, 'place' | 'quantity' | 'unit' | 'expires_on' | 'estimated' | 'thawed'>>

export type Action =
  | { type: 'item.add'; item: string; name: string }
  | { type: 'item.tick'; item: string; done: boolean }
  | { type: 'item.name'; item: string; name: string }
  | { type: 'item.delete'; item: string }
  | { type: 'item.clear'; items: string[] }
  | { type: 'usual.forget'; key: string }
  | { type: 'plan.add'; entry: string; day: string; meal: Meal; kind: Kind; recipe_id?: string; place_id?: string; title: string; servings?: number; stock?: string }
  | { type: 'plan.edit'; entry: string; day: string; meal: Meal; title?: string; servings?: number }
  | { type: 'plan.delete'; entry: string }
  | { type: 'plan.cooked'; entry: string; cooked: boolean }
  | ({ type: 'stock.add'; stock: string; name: string; leftover?: boolean; recipe_id?: string; portions?: number } & StockFields)
  | ({ type: 'stock.set'; stock: string; name?: string } & StockFields)
  | { type: 'stock.remove'; stock: string }
export type Change = Action & { id: string }

function one(week: Week, c: Change): Week {
  const { entries, items, stock } = week
  const item = (id: string, now: Partial<Item>) => ({ ...week, items: items.map((i) => (i.id === id ? { ...i, ...now } : i)) })
  const entry = (id: string, now: (e: Entry) => Partial<Entry>) => ({ ...week, entries: entries.map((e) => (e.id === id ? { ...e, ...now(e) } : e)) })
  switch (c.type) {
    case 'item.add': return items.some((i) => i.id === c.item) ? week
      : { ...week, items: [...items, { id: c.item, name: c.name, food: null, aisle: 'other', done: false, amounts: [], meals: [] }] }
    // The server alone puts a ticked item in the stock: it knows foods and how long they keep.
    case 'item.tick': return { ...item(c.item, { done: c.done }), stock: c.done ? stock : stock.filter((s) => s.id !== c.item) }
    case 'item.name': return item(c.item, { name: c.name })
    case 'item.delete': return { ...week, items: items.filter((i) => i.id !== c.item) }
    case 'item.clear': return { ...week, items: items.filter((i) => !(i.done && c.items.includes(i.id))) }
    case 'usual.forget': return { ...week, usual: week.usual?.filter((u) => u.key !== c.key) }
    case 'plan.add': return entries.some((e) => e.id === c.entry) ? week
      : { ...week, entries: [...entries, { id: c.entry, day: c.day, meal: c.meal, kind: c.kind, recipe_id: c.recipe_id ?? null, place_id: c.place_id ?? null, title: c.title, servings: c.servings ?? null, scalable: c.servings !== undefined, listed: false, cooked: false, stock_id: c.stock ?? null }] }
    case 'plan.edit': return entry(c.entry, (e) => ({ day: c.day, meal: c.meal, servings: c.servings ?? e.servings, title: e.recipe_id || e.place_id ? e.title : c.title ?? e.title }))
    case 'plan.delete': return { ...week, entries: entries.filter((e) => e.id !== c.entry) }
    case 'plan.cooked': return entry(c.entry, () => ({ cooked: c.cooked }))
    case 'stock.add': {
      if (stock.some((s) => s.id === c.stock)) return week
      const { id: _, type: _t, stock: id, ...fields } = c
      return { ...week, stock: [...stock, { food: null, place: 'pantry', quantity: null, unit: null, expires_on: null, estimated: true, thawed: false, leftover: false, recipe_id: null, portions: null, ...fields, id }] }
    }
    case 'stock.set': {
      const { id: _, type: _t, stock: id, ...fields } = c
      return { ...week, stock: stock.map((s) => (s.id === id ? { ...s, ...fields } : s)) }
    }
    case 'stock.remove': return { ...week, stock: stock.filter((s) => s.id !== c.stock) }
    default: return week // written by a newer version of the app
  }
}
export const applyChanges = (week: Week, changes: Change[]): Week => changes.reduce(one, week)
