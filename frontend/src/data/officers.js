import { useCall } from 'frappe-ui'

export function useLoanOfficers() {
  return useCall({
    url: '/api/v2/method/epasi.api.public.get_loan_officers',
    cacheKey: 'loan-officers',
  })
}
