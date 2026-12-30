import { ref } from 'vue'
import { ApiError } from './api'
import { message, toLogin } from './session'

/** Runs one server action at a time, and keeps its error message for the page. */
export function useAction() {
  const busy = ref(false)
  const error = ref('')
  async function run(action: () => Promise<unknown>): Promise<boolean> {
    if (busy.value) return false
    busy.value = true
    error.value = ''
    try {
      await action()
      return true
    } catch (e) {
      if (e instanceof ApiError && e.code === 'signed_out') toLogin()
      error.value = message(e)
      return false
    } finally {
      busy.value = false
    }
  }
  return { busy, error, run }
}
