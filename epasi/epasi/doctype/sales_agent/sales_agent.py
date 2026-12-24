import re
from urllib.parse import urlsplit, urlunsplit

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_url

from epasi.epasi.doctype.lending_country.lending_country import (
	DEFAULT_CURRENCY,
	validate_lending_currency,
)

REFERRAL_PATH = "/epasi/apply?ref="
DEFAULT_PORTS = {80, 443}
AGENT_ROLES = {"Loan Officer": "Loan Officer", "Referrer": "Referrer"}
ACTIVE_OFFICER = {"agent_type": "Loan Officer", "is_active": 1}


class SalesAgent(Document):
	def validate(self):
		if self.is_new():
			self.add_default_minimum()
		self.validate_minimums()
		self.referral_code = clean_code(self.referral_code) or self.make_referral_code()
		self.referral_link = make_referral_link(self.referral_code)

	def on_update(self):
		if self.has_value_changed("user") or self.has_value_changed("agent_type"):
			self.give_user_role()

	def give_user_role(self):
		if self.user:
			frappe.get_doc("User", self.user).add_roles(AGENT_ROLES[self.agent_type])

	def make_referral_code(self) -> str:
		base = clean_code(self.full_name.split()[0]) or "AGENT"
		code, number = base, 1
		while frappe.db.exists("Sales Agent", {"referral_code": code, "name": ["!=", self.name]}):
			number += 1
			code = f"{base}{number}"
		return code

	def add_default_minimum(self):
		if not self.commission_minimums:
			self.append("commission_minimums", {"currency": DEFAULT_CURRENCY, "minimum_principal": 0})

	def validate_minimums(self):
		currencies = [row.currency for row in self.commission_minimums]
		if len(currencies) != len(set(currencies)):
			frappe.throw(_("Add only one minimum principal for each currency"))
		for currency in currencies:
			validate_lending_currency(currency)

	def get_commission_terms(self, currency: str) -> tuple[float, float]:
		"""Rate and minimum principal. The rate is 0 when the currency has no minimum."""
		for row in self.commission_minimums:
			if row.currency == currency:
				return flt(self.commission_rate), flt(row.minimum_principal)
		return 0, 0

	def update_commission_totals(self):
		self.set("currency_totals", get_commission_totals(self.name))
		self.update_child_table("currency_totals")

	@staticmethod
	def find_by_code(referral_code: str | None) -> str | None:
		code = clean_code(referral_code)
		return code and frappe.db.get_value("Sales Agent", {"referral_code": code, "is_active": 1})

	@staticmethod
	def active_officers() -> list[dict]:
		return frappe.get_all(
			"Sales Agent", filters=ACTIVE_OFFICER, fields=["name", "full_name"], order_by="full_name"
		)

	@staticmethod
	def find_officer(name: str | None) -> str | None:
		return name and frappe.db.get_value("Sales Agent", {"name": name, **ACTIVE_OFFICER})

	@staticmethod
	def for_user(user: str | None = None, agent_type: str | None = None) -> str | None:
		filters = {"user": user or frappe.session.user, "is_active": 1}
		if agent_type:
			filters["agent_type"] = agent_type
		return frappe.db.get_value("Sales Agent", filters)


def get_commission_totals(sales_agent: str) -> list[dict]:
	rows = frappe.get_all(
		"Commission",
		filters={"sales_agent": sales_agent},
		fields=["currency", "status", {"SUM": "amount", "as": "total"}],
		group_by="currency, status",
		order_by="currency desc",
	)
	totals = {}
	for row in rows:
		total = totals.setdefault(
			row.currency, {"currency": row.currency, "earned": 0, "paid": 0, "unpaid": 0}
		)
		total[row.status.lower()] = flt(row.total)
		total["earned"] += flt(row.total)
	return list(totals.values())


def make_referral_link(code: str) -> str:
	url = urlsplit(get_url(REFERRAL_PATH + code))
	if url.port in DEFAULT_PORTS:
		url = url._replace(netloc=url.hostname)
	return urlunsplit(url)


def clean_code(code: str | None) -> str:
	return re.sub(r"[^A-Z0-9]", "", (code or "").upper())
