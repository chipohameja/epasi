<template>
  <div
    v-if="countries.length > 1"
    class="flex w-fit flex-wrap gap-1 rounded-full border border-gold-dark p-1"
    role="group"
    aria-label="Country"
  >
    <button
      v-for="option in countries"
      :key="option.name"
      type="button"
      class="rounded-full px-4 py-1.5 text-base font-semibold transition"
      :class="
        option.name === country.name
          ? 'gold-gradient text-night'
          : 'text-gold-light hover:bg-night-raised'
      "
      :aria-pressed="option.name === country.name"
      @click="chooseCountry(option.name)"
    >
      {{ option.name }}
    </button>
  </div>
</template>

<script setup>
import { chooseCountry, useCountries } from '@/data/country'

const { countries, country } = useCountries()
</script>
