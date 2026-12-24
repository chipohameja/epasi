import { useCall } from 'frappe-ui'

const longDate = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

export function useLoanPlans() {
  return useCall({ url: '/api/v2/method/epasi.api.public.get_loan_plans', cacheKey: 'loan-plans' })
}

// Kwacha is "K" in the Zambian locale, where other currencies need their own short symbol.
export function formatMoney(amount, currency) {
  return new Intl.NumberFormat('en-ZM', {
    style: 'currency',
    currency,
    currencyDisplay: currency === 'ZMW' ? 'symbol' : 'narrowSymbol',
    trailingZeroDisplay: 'stripIfInteger',
  }).format(amount || 0)
}

export function getRepayment(plan, amount) {
  const dueDate = new Date()
  dueDate.setDate(dueDate.getDate() + plan.term_days)
  const interest = (amount * plan.interest_rate) / 100
  return { interest, total: amount + interest, dueDate: longDate.format(dueDate) }
}
