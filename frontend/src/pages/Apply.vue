<template>
  <main class="mx-auto w-full max-w-lg px-4 py-8">
    <h1 class="text-6xl font-bold">Apply for a loan</h1>
    <p class="mt-2 text-p-base text-ink-gray-7">
      Fill in your details. We will contact you on WhatsApp.
    </p>
    <form class="mt-6 flex flex-col gap-5" @submit.prevent="submit">
      <section class="panel flex flex-col gap-4">
        <h2 class="text-3xl font-semibold">About you</h2>
        <CountrySwitch />
        <FormControl v-model="form.full_name" label="Full name" required />
        <FormControl
          v-model="form.whatsapp_number"
          type="tel"
          label="WhatsApp number"
          :placeholder="country?.phone_example"
          required
        />
        <FormControl v-model="form.nrc_number" :label="country?.identity_label || 'ID number'" />
        <FormControl v-model="form.address" label="Address or town" />
      </section>

      <section class="panel flex flex-col gap-4">
        <h2 class="text-3xl font-semibold">Your loan</h2>
        <FormControl
          v-model="form.loan_plan"
          type="select"
          label="Loan plan"
          :options="planOptions"
          required
        />
        <FormControl
          v-model="form.amount"
          type="number"
          :label="`Amount (${currency})`"
          :description="amountHint"
          required
        />
        <FormControl v-model="form.purpose" type="select" label="Purpose" :options="purposes" />
        <FormControl
          v-if="officers.data?.length"
          v-model="form.loan_officer"
          type="select"
          label="Loan officer"
          description="Optional. If someone already referred you to us, you stay with them."
          :options="officerOptions"
        />
        <RepaymentPreview v-if="showPreview" :plan="selectedPlan" :amount="Number(form.amount)" />
      </section>

      <section class="panel flex flex-col gap-4">
        <h2 class="text-3xl font-semibold">Your collateral</h2>
        <FormControl
          v-model="form.collateral_description"
          type="textarea"
          label="What are you offering as collateral?"
          placeholder="For example: Samsung 55 inch TV, 2 years old"
          required
        />
        <FormControl
          v-model="form.estimated_value"
          type="number"
          :label="`Estimated value (${currency})`"
        />
        <PhotoPicker v-model="form.photos" />
      </section>

      <ErrorMessage :message="errorMessage" />
      <button type="submit" class="gold-button disabled:opacity-60" :disabled="application.loading">
        {{ application.loading ? 'Sending…' : 'Submit application' }}
      </button>
    </form>
  </main>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ErrorMessage, FormControl, useCall } from 'frappe-ui'
import CountrySwitch from '@/components/CountrySwitch.vue'
import PhotoPicker from '@/components/PhotoPicker.vue'
import RepaymentPreview from '@/components/RepaymentPreview.vue'
import { useCountryPlans } from '@/data/country'
import { useLoanOfficers } from '@/data/officers'
import { formatMoney } from '@/data/plans'
import { getReferral } from '@/utils/referral'

const router = useRouter()
const purposes = ['Personal', 'Business', 'Asset Financing', 'Education']
const form = reactive({
  full_name: '',
  whatsapp_number: '',
  nrc_number: '',
  address: '',
  loan_plan: useRoute().query.plan || '',
  amount: null,
  purpose: '',
  loan_officer: '',
  collateral_description: '',
  estimated_value: null,
  photos: [],
})
const formError = ref('')

const { country, countryPlans, showCountryOfPlan } = useCountryPlans()
const currency = computed(() => country.value?.currency || '')
const officers = useLoanOfficers()

const application = useCall({
  url: '/api/v2/method/epasi.api.public.submit_application',
  method: 'POST',
  immediate: false,
  onSuccess: (data) => router.push({ name: 'ThankYou', params: { application: data.name } }),
})

const planOptions = computed(() =>
  countryPlans.value.map((plan) => ({
    label: `${plan.name} at ${plan.interest_rate}%`,
    value: plan.name,
  }))
)

const officerOptions = computed(() => [
  { label: 'No preference', value: '' },
  ...(officers.data || []).map((officer) => ({ label: officer.full_name, value: officer.name })),
])

const selectedPlan = computed(() => countryPlans.value.find((plan) => plan.name === form.loan_plan))

const amountHint = computed(() => {
  const plan = selectedPlan.value
  return plan
    ? `Between ${formatMoney(plan.minimum_amount, plan.currency)} and ${formatMoney(
        plan.maximum_amount,
        plan.currency
      )}`
    : ''
})

const showPreview = computed(() => {
  const plan = selectedPlan.value
  const amount = Number(form.amount)
  return plan && amount >= plan.minimum_amount && amount <= plan.maximum_amount
})

showCountryOfPlan(form.loan_plan)
watch(country, (_, previous) => {
  if (previous && !selectedPlan.value) form.loan_plan = ''
})

const errorMessage = computed(
  () => formError.value || application.error?.message?.replace(/^\w+Error: /, '')
)

function submit() {
  formError.value = form.photos.length ? '' : 'Add at least one photo of your collateral.'
  if (!formError.value) application.submit({ ...form, referral_code: getReferral() })
}
</script>
