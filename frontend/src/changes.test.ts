import assert from 'node:assert/strict'
import { test } from 'node:test'
import { applyChanges, type Action, type Change, type Week } from './changes.ts'

const empty: Week = { entries: [], items: [] }
let n = 0
const c = (action: Action): Change => ({ ...action, id: String(n++) })

test('a tick and an edit both survive, in any order', () => {
  const start = applyChanges(empty, [c({ type: 'item.add', item: 'a', name: 'lait' })])
  const tick = c({ type: 'item.tick', item: 'a', done: true })
  const edit = c({ type: 'item.name', item: 'a', name: 'lait entier' })
  for (const order of [[tick, edit], [edit, tick]]) {
    const [item] = applyChanges(start, order).items
    assert.deepEqual([item!.name, item!.done], ['lait entier', true])
  }
})

test('applying the same changes again gives the same week', () => {
  const changes = [
    c({ type: 'item.add', item: 'a', name: 'lait' }), c({ type: 'item.add', item: 'b', name: 'pain' }), c({ type: 'item.tick', item: 'b', done: true }),
    c({ type: 'plan.add', entry: 'e', day: '2026-01-01', meal: 'lunch', kind: 'text', title: 'Fête' }), c({ type: 'plan.edit', entry: 'e', day: '2026-01-02', meal: 'dinner', title: 'Noël' }),
  ]
  const once = applyChanges(empty, changes)
  assert.deepEqual(applyChanges(once, changes), once)
  assert.deepEqual([once.entries[0]!.day, once.entries[0]!.title], ['2026-01-02', 'Noël'])
})

test('emptying the basket spares what was put back, and changes to gone things do nothing', () => {
  const week = applyChanges(empty, [c({ type: 'item.add', item: 'a', name: 'lait' }), c({ type: 'item.clear', items: ['a'] })])
  assert.equal(week.items.length, 1)
  const gone = applyChanges(week, [c({ type: 'item.delete', item: 'a' }), c({ type: 'item.tick', item: 'a', done: true }), c({ type: 'plan.edit', entry: 'x', day: '2026-01-01', meal: 'lunch' })])
  assert.deepEqual(gone, empty)
})
