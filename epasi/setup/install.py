import frappe

from epasi.epasi.doctype.lending_country.lending_country import DEFAULT_CURRENCY

LENDING_COUNTRIES = [
	{
		"country": "Zambia",
		"currency": DEFAULT_CURRENCY,
		"phone_code": "260",
		"phone_example": "0972 616 440",
		"identity_label": "NRC number",
	},
	{
		"country": "South Africa",
		"currency": "ZAR",
		"phone_code": "27",
		"phone_example": "082 123 4567",
		"identity_label": "SA ID number",
	},
]
LOAN_PLANS = [
	{"plan_name": "2 Weeks", "interest_rate": 26, "term_days": 14},
	{"plan_name": "1 Month", "interest_rate": 40, "term_days": 30},
]
DEFAULT_LIMITS = {"minimum_amount": 100, "maximum_amount": 50000}


def after_install():
	set_default_currency()
	create_lending_countries()
	create_loan_plans()


def set_default_currency():
	frappe.db.set_value("Currency", DEFAULT_CURRENCY, "enabled", 1)
	frappe.db.set_single_value("System Settings", "currency", DEFAULT_CURRENCY)
	frappe.db.set_default("currency", DEFAULT_CURRENCY)


def create_lending_countries():
	for country in LENDING_COUNTRIES:
		if not frappe.db.exists("Lending Country", country["country"]):
			frappe.get_doc(doctype="Lending Country", **country).insert(ignore_permissions=True)


def create_loan_plans():
	for plan in LOAN_PLANS:
		if not frappe.db.exists("Loan Plan", plan["plan_name"]):
			frappe.get_doc(doctype="Loan Plan", **plan, **DEFAULT_LIMITS).insert(ignore_permissions=True)
