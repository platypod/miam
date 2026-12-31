import { onActivated } from 'vue'

/** For a list kept while one of its details is open (KeepAlive in App.vue). `back` runs when
    we return to it from a detail, `enter` when it is opened again in any other way. */
export function onReturn(back: () => void, enter: () => void) {
  let first = true
  let read = Date.now()
  onActivated(() => {
    if (first) { first = false; return }
    const from = String(history.state?.forward ?? '')
    if (/^\/(places|recipes)\//.test(from) && Date.now() - read < 30 * 60_000) return back()
    read = Date.now()
    enter()
  })
}
