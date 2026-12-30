<script setup lang="ts">
import { ref } from 'vue'
import { api } from './api'
import { here } from './session'
import { useAction } from './useAction'

const photo = defineModel<string | null>({ default: null })
const { busy, error, run } = useAction()
const input = ref<HTMLInputElement>()

/** Made smaller on the phone: quicker to send. The server does it again anyway. */
async function shrink(file: File): Promise<Blob> {
  try {
    const image = await createImageBitmap(file, { imageOrientation: 'from-image' })
    const scale = Math.min(1, 1600 / Math.max(image.width, image.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(image.width * scale)
    canvas.height = Math.round(image.height * scale)
    canvas.getContext('2d')!.drawImage(image, 0, 0, canvas.width, canvas.height)
    return await new Promise<Blob>((resolve) => canvas.toBlob((b) => resolve(b ?? file), 'image/jpeg', 0.85))
  } catch { return file }
}
const send = () => run(async () => {
  const file = input.value?.files?.[0]
  if (!file) return
  try { photo.value = (await api<{ id: string }>('POST', here('/photos'), await shrink(file))).id }
  finally { if (input.value) input.value.value = '' }
})
</script>

<template>
  <div class="photo-field">
    <img v-if="photo" :src="`/api${here(`/photos/${photo}`)}`" alt="" />
    <input ref="input" type="file" accept="image/jpeg,image/png,image/webp" hidden @change="send" />
    <button type="button" class="quiet small" :disabled="busy" @click="input?.click()">{{ busy ? $t('common.loading') : photo ? $t('photo.change') : $t('photo.add') }}</button>
    <button v-if="photo" type="button" class="danger small" @click="photo = null">{{ $t('photo.remove') }}</button>
    <span v-if="error" class="error" role="alert">{{ error }}</span>
  </div>
</template>
