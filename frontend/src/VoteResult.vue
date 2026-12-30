<script setup lang="ts">
import type { VoteState } from './api'
defineProps<{ vote: VoteState }>()
</script>

<template>
  <ul class="list">
    <li v-for="o in vote.options" :key="o.id">
      <span><strong v-if="vote.leading.includes(o.id)">{{ o.title }} · {{ $t(vote.leading.length > 1 ? 'vote.tied' : vote.open ? 'vote.leads' : 'vote.wins') }}</strong><s v-else-if="o.no">{{ o.title }}</s><template v-else>{{ o.title }}</template>
        <span class="soft block">{{ [o.yes ? $t('vote.countYes', { n: o.yes }) : '', o.ok ? $t('vote.countOk', { n: o.ok }) : '', o.no ? $t('vote.countNo', { n: o.no }, o.no) : ''].filter(Boolean).join(' · ') || '–' }}</span>
      </span>
    </li>
  </ul>
  <p class="soft">{{ vote.voters.length ? $t('vote.voters', { n: vote.voters.length, names: vote.voters.join(', ') }, vote.voters.length) : $t('vote.nobody') }}</p>
  <p v-if="vote.voters.length && !vote.leading.length">{{ $t('vote.allRefused') }}</p>
</template>
