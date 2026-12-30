import { reactive } from 'vue'

export interface Timer { id: number; label: string; end: number; rang: boolean }

// Kept for the tab, so a reload in the middle of cooking loses nothing.
const KEY = 'miam.timers'
export const clock = reactive({ now: Date.now() })
export const timers = reactive<Timer[]>(JSON.parse(sessionStorage.getItem(KEY) ?? '[]'))
let audio: AudioContext | undefined
let ticking: ReturnType<typeof setInterval> | undefined

const save = () => sessionStorage.setItem(KEY, JSON.stringify(timers))

/** Phones only let a page make sound after a tap: called from the button that starts a timer,
 * and from the first tap on the page for timers that outlived a reload. */
export function unlock() {
  try {
    audio ??= new AudioContext()
    void audio.resume()
  } catch { /* no sound here: the timer still shows and vibrates */ }
}

function ring() {
  navigator.vibrate?.([400, 200, 400, 200, 400])
  if (!audio) return
  for (let i = 0; i < 6; i++) {
    const at = audio.currentTime + i * 0.5
    const tone = audio.createOscillator()
    const volume = audio.createGain()
    tone.frequency.value = 880
    volume.gain.setValueAtTime(0.4, at)
    volume.gain.exponentialRampToValueAtTime(0.001, at + 0.35)
    tone.connect(volume).connect(audio.destination)
    tone.start(at)
    tone.stop(at + 0.4)
  }
}

function tick() {
  clock.now = Date.now()
  for (const timer of timers) if (!timer.rang && timer.end <= clock.now) {
    timer.rang = true
    save()
    ring()
  }
  if (timers.every((t) => t.rang)) { clearInterval(ticking); ticking = undefined }
}
const run = () => { ticking ??= setInterval(tick, 250) }
if (timers.some((t) => !t.rang)) run()

export function start(label: string, seconds: number) {
  unlock()
  clock.now = Date.now()
  timers.push({ id: clock.now + Math.random(), label, end: clock.now + seconds * 1000, rang: false })
  save()
  run()
}

export function stop(id: number) {
  timers.splice(timers.findIndex((t) => t.id === id), 1)
  save()
}

export function remaining(timer: Timer): string {
  const left = Math.max(0, Math.ceil((timer.end - clock.now) / 1000))
  const two = (n: number) => String(n).padStart(2, '0')
  const h = Math.floor(left / 3600)
  return `${h ? `${h}:` : ''}${two(Math.floor(left / 60) % 60)}:${two(left % 60)}`
}
