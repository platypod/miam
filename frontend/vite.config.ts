import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      // Lets the manifest through an access gate such as Authelia.
      useCredentials: true,
      // Sign-in leaves for the provider through /api: it must reach the server.
      workbox: { navigateFallbackDenylist: [/^\/api\//] },
      manifest: {
        name: 'Miam',
        short_name: 'Miam',
        description: 'Vos repas, à la maison et au restaurant.',
        lang: 'fr',
        theme_color: '#c2410c',
        background_color: '#fff9f3',
        display: 'standalone',
        start_url: '/',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
        // Android only. iPhones go through a Shortcut that opens the same address.
        share_target: {
          action: '/share',
          method: 'GET',
          params: { title: 'title', text: 'text', url: 'url' },
        },
      },
    }),
  ],
  server: { proxy: { '/api': 'http://localhost:8080' } },
})
