/** Comparable text: no accents, no capitals, "oeuf" and "œuf" alike. */
export const plain = (text: string) => text.toLowerCase().replaceAll('œ', 'oe').normalize('NFD').replace(/\p{M}/gu, '')

/** Words to look for in `plain` text. Without their plural, so "oeufs" finds "oeuf". */
export const searchWords = (text: string) => plain(text).split(/[^\p{L}\d]+/u).filter(Boolean).map((w) => (w.length > 3 ? w.replace(/[sx]$/, '') : w))
