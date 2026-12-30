<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type HouseVote } from '../api'
import { planned, shortlist } from '../deciding'
import InviteLink from '../InviteLink.vue'
import { here } from '../session'
import { useAction } from '../useAction'
import VoteResult from '../VoteResult.vue'
import { asDate, change } from '../week'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const path = `/votes/${route.params.id}`
const vote = ref<HouseVote | null>(null)
const load = async () => { vote.value = await api<HouseVote>('GET', here(path), undefined, 15_000) }
onMounted(() => run(load))
const timer = setInterval(() => { if (vote.value?.open && !busy.value && document.visibilityState === 'visible') load().catch(() => {}) }, 5000)
onBeforeUnmount(() => clearInterval(timer))

const best = computed(() => vote.value?.options.filter((o) => vote.value!.leading.includes(o.id)) ?? [])
const token = computed(() => vote.value?.url.split('#')[1])
const close = () => run(async () => { await api('POST', here(`${path}/close`)); await load() })
const remove = () => { if (confirm(t('vote.confirmDelete'))) run(async () => { await api('DELETE', here(path)); router.replace('/decide') }) }
const plan = () => { change(planned(best.value[0]!, vote.value!.day, vote.value!.meal)); router.replace({ path: '/week', query: { from: vote.value!.day } }) }
const wheel = () => { shortlist.list = best.value.map(({ id, kind, title, recipe_id, place_id, stock_id }) => ({ key: `vote:${id}`, kind, title, recipe_id, place_id, stock_id })); router.push({ path: '/decide', query: { day: vote.value!.day, meal: vote.value!.meal } }) }
</script>

<template>
  <p><RouterLink to="/decide">‹ {{ $t('decide.title') }}</RouterLink></p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="vote">
    <h1>{{ vote.title }}</h1>
    <p class="soft">{{ $d(asDate(vote.day), 'weekday') }} · {{ $t(`week.${vote.meal}`) }} · {{ vote.open ? $t('vote.until', { date: $d(new Date(vote.closes_at), 'moment') }) : $t('vote.closed') }}</p>
    <VoteResult :vote="vote" />
    <template v-if="vote.open">
      <InviteLink :url="vote.url" :text="$t('vote.sendLink')" />
      <div class="actions">
        <RouterLink class="button" :to="`/vote#${token}`">{{ $t('vote.mine') }}</RouterLink>
        <button class="quiet" :disabled="busy" @click="close">{{ $t('vote.close') }}</button>
      </div>
    </template>
    <div v-else-if="best.length" class="actions">
      <button v-if="best.length === 1" @click="plan">{{ $t('week.add') }}</button>
      <button v-else @click="wheel">{{ $t('vote.breakTie') }}</button>
    </div>
    <div class="actions" style="margin-top: 32px"><button class="danger" :disabled="busy" @click="remove">{{ $t('common.delete') }}</button></div>
  </template>
</template>
