import './look'
import { registerSW } from 'virtual:pwa-register'
import { createApp } from 'vue'
import App from './App.vue'
import { i18n } from './i18n'
import router from './router'
import './style.css'
import { start } from './week'

// A voter without an account installs nothing.
if (location.pathname !== '/vote') registerSW({ immediate: true })
createApp(App).use(i18n).use(router).mount('#app')
start()
