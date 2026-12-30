import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const css = readFileSync(new URL('./style.css', import.meta.url), 'utf8')
const rules = [...css.matchAll(/^:root([^{]*)\{([^}]*)\}/gm)].map(([, on, body]) => ({
  theme: on!.match(/theme="(\w+)"/)?.[1], palette: on!.match(/palette="(\w+)"/)?.[1],
  colours: Object.fromEntries([...body!.matchAll(/--([\w-]+): (#[0-9a-f]{6})/g)].map((m) => [m[1]!, m[2]!])),
}))
const light = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
}
const contrast = (a: string, b: string) => { const [x, y] = [light(a), light(b)].sort((m, n) => n - m); return (x! + 0.05) / (y! + 0.05) }

test('every colour choice can be read', () => {
  for (const theme of [undefined, 'dark']) for (const palette of ['orange', 'green', 'blue', 'purple', 'grey']) {
    const c = Object.assign({}, ...rules.filter((r) => (!r.theme || r.theme === theme) && (!r.palette || r.palette === palette))
      // As the browser does: the more precise rule wins.
      .sort((a, b) => Number(!!a.theme) + Number(!!a.palette) - Number(!!b.theme) - Number(!!b.palette)).map((r) => r.colours)) as Record<string, string>
    for (const [text, back] of [['ink', 'bg'], ['ink', 'card'], ['soft', 'bg'], ['soft', 'card'], ['accent', 'bg'], ['accent', 'card'], ['on-accent', 'accent'], ['danger', 'bg'], ['danger', 'card']] as const) {
      const got = contrast(c[text]!, c[back]!)
      assert.ok(got >= 4.5, `${theme ?? 'light'} ${palette}: ${text} on ${back} is ${got.toFixed(2)}`)
    }
  }
})
