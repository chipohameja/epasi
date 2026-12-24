import re

import frappe
from frappe import _
from frappe.model.document import Document

from epasi.epasi.doctype.lending_country.lending_country import DEFAULT_COUNTRY
from epasi.epasi.doctype.sales_agent.sales_agent import SalesAgent


class Borrower(Document):
	def before_naming(self):
		self.set_whatsapp_number()

	def validate(self):
		self.set_whatsapp_number()
		if self.is_new() and not self.sales_agent:
			self.sales_agent = SalesAgent.for_user(agent_type="Loan Officer")

	def set_whatsapp_number(self):
		self.whatsapp_number = normalize_whatsapp_number(self.whatsapp_number, self.country)

	def update_totals(self):
		totals = frappe.get_all(
			"Loan",
			filters={"borrower": self.name, "docstatus": 1},
			fields=[
				"currency",
				{"SUM": "principal", "as": "total_borrowed"},
				{"SUM": "outstanding", "as": "total_outstanding"},
			],
			group_by="currency",
			order_by="currency desc",
		)
		self.set("currency_totals", totals)
		self.update_child_table("currency_totals")

	@staticmethod
	def get_or_create(
		full_name: str,
		whatsapp_number: str,
		nrc_number: str | None = None,
		address: str | None = None,
		country: str | None = None,
	) -> "Borrower":
		country = country or DEFAULT_COUNTRY
		number = normalize_whatsapp_number(whatsapp_number, country)
		if frappe.db.exists("Borrower", number):
			borrower = frappe.get_doc("Borrower", number)
		else:
			borrower = frappe.new_doc("Borrower", whatsapp_number=number, country=country)
		borrower.full_name = full_name
		borrower.nrc_number = nrc_number or borrower.nrc_number
		borrower.address = address or borrower.address
		return borrower.save(ignore_permissions=True)


def normalize_whatsapp_number(number: str, country: str | None = None) -> str:
	digits = re.sub(r"\D", "", number or "")
	if digits.startswith("0"):
		digits = get_phone_detail(country, "phone_code") + digits[1:]
	if not 11 <= len(digits) <= 15:
		example = get_phone_detail(country, "phone_example")
		frappe.throw(_("Enter a valid WhatsApp number, for example {0}").format(example))
	return digits


def get_phone_detail(country: str | None, fieldname: str) -> str:
	return frappe.get_cached_value("Lending Country", country or DEFAULT_COUNTRY, fieldname) or ""
