/** Fair draws. `random` gives a number from 0 to 1, 1 excluded. */
export const chance = () => crypto.getRandomValues(new Uint32Array(1))[0]! / 2 ** 32

export function shuffled<T>(list: T[], random = chance): T[] {
  const out = [...list]
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1))
    ;[out[i], out[j]] = [out[j]!, out[i]!]
  }
  return out
}

/** Where the wheel stops, in degrees, so that the pointer at the top is on slice `index`. */
export function stopAt(index: number, slices: number, from: number, random = chance): number {
  const slice = 360 / slices
  const inside = (index + 0.15 + random() * 0.7) * slice // never on a line between two
  const turn = (((360 - inside - from) % 360) + 360) % 360
  return from + 5 * 360 + turn
}
export const sliceAt = (angle: number, slices: number) => Math.floor(((360 - (angle % 360)) % 360) / (360 / slices))

/** A tournament: the first two meet, the winner waits at the end of the line. */
export const play = <T>(line: T[], winner: 0 | 1): T[] => [...line.slice(2), line[winner]!]
