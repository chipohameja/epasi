import frappe
from frappe import _
from frappe.utils import getdate

from epasi.epasi.doctype.lending_country.lending_country import DEFAULT_CURRENCY
from epasi.epasi.money import EXPENSES, INTEREST, RECOVERY, MoneySummary

COLUMNS = {"interest_collected": INTEREST, "recovery_income": RECOVERY, "expenses": EXPENSES}


def execute(filters=None):
	report = ProfitSummary(filters or {})
	return report.get_columns(), report.get_data(), None, None, report.get_summary()


class ProfitSummary:
	def __init__(self, filters: dict):
		self.from_date = getdate(filters.get("from_date"))
		self.to_date = getdate(filters.get("to_date"))
		self.currency = filters.get("currency") or DEFAULT_CURRENCY
		if self.from_date > self.to_date:
			frappe.throw(_("From Date must be before To Date"))

	@property
	def period(self) -> tuple:
		return self.from_date, self.to_date, self.currency

	def get_data(self) -> list[dict]:
		totals = {column: ledger.by_date(*self.period) for column, ledger in COLUMNS.items()}
		days = sorted(set().union(*totals.values()))
		return [self.get_row(day, totals) for day in days]

	def get_row(self, day, totals: dict) -> dict:
		row = {
			"date": day,
			"currency": self.currency,
			**{column: totals[column].get(day, 0) for column in COLUMNS},
		}
		row["net_profit"] = row["interest_collected"] + row["recovery_income"] - row["expenses"]
		return row

	def get_summary(self) -> list[dict]:
		summary = MoneySummary(*self.period)
		return [
			self.get_total(_("Interest Collected"), summary.interest_collected),
			self.get_total(_("Recovery Income"), summary.recovery_income),
			self.get_total(_("Expenses"), summary.expenses, "Red"),
			self.get_total(
				_("Net Profit"), summary.net_profit, "Green" if summary.net_profit >= 0 else "Red"
			),
		]

	def get_total(self, label: str, value: float, indicator: str | None = None) -> dict:
		return {
			"label": label,
			"value": value,
			"datatype": "Currency",
			"currency": self.currency,
			"indicator": indicator,
		}

	def get_columns(self) -> list[dict]:
		labels = {
			"interest_collected": _("Interest Collected"),
			"recovery_income": _("Recovery Income"),
			"expenses": _("Expenses"),
			"net_profit": _("Net Profit"),
		}
		columns = [{"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 120}]
		return columns + [
			{"fieldname": name, "label": label, "fieldtype": "Currency", "options": "currency", "width": 160}
			for name, label in labels.items()
		]
