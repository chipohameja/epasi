import re

import frappe
from frappe import _
from frappe.model.document import Document

DEFAULT_COUNTRY = "Zambia"
DEFAULT_CURRENCY = "ZMW"
PUBLIC_FIELDS = ["name", "currency", "phone_example", "identity_label"]


class LendingCountry(Document):
	def validate(self):
		self.phone_code = re.sub(r"\D", "", self.phone_code or "")
		if not self.phone_code:
			frappe.throw(_("Enter the phone code as digits, for example 260"))

	def on_update(self):
		frappe.db.set_value("Currency", self.currency, "enabled", 1)

	def on_trash(self):
		if plan := frappe.db.exists("Loan Plan", {"currency": self.currency}):
			frappe.throw(_("Loan Plan {0} uses the currency of this country").format(plan))

	@staticmethod
	def currencies() -> list[str]:
		"""Lending currencies, the default currency first."""
		currencies = frappe.get_all("Lending Country", pluck="currency", order_by="country")
		return sorted(currencies, key=lambda currency: currency != DEFAULT_CURRENCY)

	@staticmethod
	def with_active_plans() -> list[dict]:
		currencies = frappe.get_all("Loan Plan", filters={"is_active": 1}, pluck="currency", distinct=True)
		countries = frappe.get_all(
			"Lending Country",
			filters={"currency": ["in", currencies or [""]]},
			fields=PUBLIC_FIELDS,
			order_by="country",
		)
		return sorted(countries, key=lambda country: country.name != DEFAULT_COUNTRY)

	@staticmethod
	def for_plan(loan_plan: str) -> str | None:
		currency = frappe.db.get_value("Loan Plan", loan_plan, "currency")
		return currency and frappe.db.get_value("Lending Country", {"currency": currency})


def validate_lending_currency(currency: str):
	if not frappe.db.exists("Lending Country", {"currency": currency}):
		frappe.throw(_("Add a Lending Country for {0} before you use this currency").format(currency))


@frappe.whitelist(methods=["GET", "POST"])
@frappe.validate_and_sanitize_search_inputs
def search_lending_currencies(
	doctype: str,
	txt: str,
	searchfield: str,
	start: int,
	page_len: int,
	filters: dict | list | str | None = None,
) -> list[list[str]]:
	frappe.has_permission("Lending Country", throw=True)
	return [[currency] for currency in LendingCountry.currencies() if txt.lower() in currency.lower()]
