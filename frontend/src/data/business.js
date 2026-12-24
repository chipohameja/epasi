export const tagline = 'Umo nchito ufukuma ku chunga.'
export const taglineMeaning = 'Hard work brings success.'

export const services = [
  'Personal loans',
  'Business loans',
  'Asset financing',
  'Education loans',
  'Flexible repayment plans',
]

export const contacts = [
  {
    name: 'Emmanuel Pasi Sialubala',
    role: 'Founder & CEO',
    whatsapp: '260972616440',
    phone: '+260 972 616 440',
  },
]

export const email = 'epasimoneysolutions@gmail.com'
export const town = 'Mazabuka, Zambia'

export function whatsappLink(number, message = '') {
  return `https://wa.me/${number}${message ? `?text=${encodeURIComponent(message)}` : ''}`
}
