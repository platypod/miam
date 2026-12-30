<script setup lang="ts">
import { api, type Me } from './api'
import { PALETTES, START_PAGES, TEXT_SIZES, THEMES, useLook, type Look } from './look'
import { session } from './session'
import { useAction } from './useAction'

const { error, run } = useAction()
const PAGES = { week: 'nav.week', tonight: 'tonight.title', shopping: 'nav.shopping', recipes: 'nav.recipes', places: 'nav.places' }

/** Shown at once, then saved. Back to what it was if that fails. */
async function choose(choice: Partial<Look>) {
  const before = session.me!
  session.me = { ...before, ...choice }
  useLook(session.me)
  if (await run(async () => { await api<Me>('PATCH', '/me', choice) })) return
  session.me = before
  useLook(before)
}
</script>

<template>
  <h2>{{ $t('look.title') }}</h2>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <div class="card look">
    <div role="group" :aria-label="$t('look.theme')"><span class="soft">{{ $t('look.theme') }}</span>
      <div class="chips"><button v-for="x in THEMES" :key="x" class="small" :class="{ quiet: session.me?.theme !== x }" :aria-pressed="session.me?.theme === x" @click="choose({ theme: x })">{{ $t(`look.${x}`) }}</button></div>
    </div>
    <div role="group" :aria-label="$t('look.palette')"><span class="soft">{{ $t('look.palette') }}</span>
      <div class="chips"><button v-for="x in PALETTES" :key="x" class="small quiet swatch" :data-palette="x" :aria-pressed="session.me?.palette === x" @click="choose({ palette: x })"><span class="dot" />{{ $t(`look.${x}`) }}</button></div>
    </div>
    <div role="group" :aria-label="$t('look.text')"><span class="soft">{{ $t('look.text') }}</span>
      <div class="chips"><button v-for="x in TEXT_SIZES" :key="x" class="small" :class="{ quiet: session.me?.text_size !== x }" :aria-pressed="session.me?.text_size === x" @click="choose({ text_size: x })">{{ $t(`look.${x}`) }}</button></div>
    </div>
    <label>{{ $t('look.start') }}
      <select :value="session.me?.start_page" @change="choose({ start_page: ($event.target as HTMLSelectElement).value as Look['start_page'] })">
        <option v-for="x in START_PAGES" :key="x" :value="x">{{ $t(PAGES[x]) }}</option>
      </select>
    </label>
    <p class="soft" style="margin: 0">{{ $t('look.help') }}</p>
  </div>
</template>
