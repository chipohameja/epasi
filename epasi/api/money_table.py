from functools import cached_property

import frappe
from frappe import _
from frappe.utils import flt, get_first_day, today

from epasi.epasi.doctype.lending_country.lending_country import LendingCountry
from epasi.epasi.money import COLLECTED, COMMISSION_PAID, LENT, MoneySummary

UNPAID_STATUSES = ["Active", "Overdue", "Defaulted"]


class MoneyTable:
	"""The dashboard money figures, one value for each lending currency."""

	def as_dict(self) -> dict:
		return {"currencies": self.currencies, "rows": [*self.get_balances(), *self.get_month_figures()]}

	@cached_property
	def currencies(self) -> list[str]:
		return LendingCountry.currencies()

	def get_balances(self) -> list[dict]:
		unpaid = {"docstatus": 1, "status": ["in", UNPAID_STATUSES]}
		overdue = {"docstatus": 1, "status": "Overdue"}
		return [
			self.get_balance(_("Total Outstanding"), "Loan", "outstanding", unpaid),
			self.get_balance(_("Overdue Amount"), "Loan", "outstanding", overdue),
			self.get_balance(_("Unpaid Commissions"), "Commission", "amount", {"status": "Unpaid"}),
		]

	def get_balance(self, label: str, doctype: str, fieldname: str, filters: dict) -> dict:
		totals = total_by_currency(doctype, fieldname, **filters)
		return self.get_row(label, doctype, filters, lambda currency: totals.get(currency, 0))

	def get_month_figures(self) -> list[dict]:
		submitted, paid = {"docstatus": 1}, {"status": "Paid"}
		return [
			self.get_row(_("Lent This Month"), "Loan", submitted, self.sum_month(LENT)),
			self.get_row(_("Collected This Month"), "Loan Repayment", submitted, self.sum_month(COLLECTED)),
			self.get_row(
				_("Commission Paid This Month"), "Commission", paid, self.sum_month(COMMISSION_PAID)
			),
			self.get_row(_("Net Profit This Month"), "Expense", {}, self.get_net_profit),
		]

	def get_row(self, label: str, doctype: str, filters: dict, get_value) -> dict:
		values = {currency: get_value(currency) for currency in self.currencies}
		return {"label": label, "doctype": doctype, "filters": filters, "values": values}

	def sum_month(self, ledger):
		return lambda currency: ledger.total(get_first_day(today()), today(), currency)

	def get_net_profit(self, currency: str) -> float:
		return MoneySummary(get_first_day(today()), today(), currency).net_profit


def total_by_currency(doctype: str, fieldname: str, **filters) -> dict:
	rows = frappe.get_all(
		doctype,
		filters=filters,
		fields=["currency", {"SUM": fieldname, "as": "total"}],
		group_by="currency",
		order_by="currency",
	)
	return {row.currency: flt(row.total) for row in rows}
