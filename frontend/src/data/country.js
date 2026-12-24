import { computed, ref, watch } from 'vue'
import { useCall } from 'frappe-ui'
import { useLoanPlans } from '@/data/plans'

const STORAGE_KEY = 'epasi-country'
const chosenName = ref(localStorage.getItem(STORAGE_KEY))

export function chooseCountry(name) {
  chosenName.value = name
  localStorage.setItem(STORAGE_KEY, name)
}

export function useCountries() {
  const call = useCall({
    url: '/api/v2/method/epasi.api.public.get_lending_countries',
    cacheKey: 'lending-countries',
  })
  const countries = computed(() => call.data || [])
  const country = computed(
    () => countries.value.find(({ name }) => name === chosenName.value) || countries.value[0]
  )
  return { countries, country }
}

export function useCountryPlans() {
  const plans = useLoanPlans()
  const { countries, country } = useCountries()
  const countryPlans = computed(() =>
    (plans.data || []).filter((plan) => plan.currency === country.value?.currency)
  )

  // A link to a plan opens the form in the country of that plan.
  function showCountryOfPlan(planName) {
    const planCountry = computed(() => {
      const plan = (plans.data || []).find(({ name }) => name === planName)
      return plan && countries.value.find(({ currency }) => currency === plan.currency)
    })
    const stop = watch(
      planCountry,
      (found) => {
        if (!found) return
        chooseCountry(found.name)
        queueMicrotask(() => stop())
      },
      { immediate: true }
    )
  }

  return { country, countryPlans, showCountryOfPlan }
}
