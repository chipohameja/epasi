from functools import wraps

import frappe
from frappe import _
from frappe.utils import (
	add_days,
	add_months,
	formatdate,
	get_first_day,
	get_first_day_of_week,
	get_last_day,
	today,
)

from epasi.api.money_table import UNPAID_STATUSES, MoneyTable, total_by_currency
from epasi.epasi.doctype.lending_country.lending_country import DEFAULT_CURRENCY, LendingCountry
from epasi.epasi.money import COLLECTED, LENT, MoneySummary
from epasi.epasi.report.daily_operations.daily_operations import ACTIVITIES

MANAGER_ROLES = ("Loan Manager", "System Manager")


def has_app_permission() -> bool:
	return bool(set(MANAGER_ROLES) & set(frappe.get_roles()))


def manager_only(method):
	@frappe.whitelist()
	@wraps(method)
	def wrapper(*args, **kwargs):
		frappe.only_for(MANAGER_ROLES)
		return method(*args, **kwargs)

	return wrapper


def card(value, doctype: str, **route_options) -> dict:
	return {
		"value": value,
		"fieldtype": "Int",
		"route": ["List", doctype],
		"route_options": route_options,
	}


def count(doctype: str, filters: dict) -> int:
	return frappe.db.count(doctype, filters)


@manager_only
def get_pending_applications(filters=None) -> dict:
	return card(count("Loan Application", {"status": "Pending"}), "Loan Application", status="Pending")


@manager_only
def get_reviews_awaiting_approval(filters=None) -> dict:
	return card(count("Review", {"is_published": 0}), "Review", is_published=0)


@manager_only
def get_loans_due_today(filters=None) -> dict:
	filters = {"docstatus": 1, "status": "Active", "due_date": today()}
	return card(count("Loan", filters), "Loan", status="Active", due_date=today())


@manager_only
def get_overdue_loans(filters=None) -> dict:
	return card(count("Loan", {"docstatus": 1, "status": "Overdue"}), "Loan", status="Overdue")


@manager_only
def get_money_table() -> dict:
	return MoneyTable().as_dict()


@manager_only
def get_chart(chart_name: str | None = None, **kwargs) -> dict:
	builders = {
		"Lent vs Collected": get_lent_vs_collected,
		"Net Profit by Month": get_net_profit_by_month,
		"Outstanding by Status": get_outstanding_by_status,
		"Loans by Plan": get_loans_by_plan,
	}
	if chart_name not in builders:
		frappe.throw(_("Unknown chart {0}").format(chart_name))
	filters = frappe.parse_json(kwargs.get("filters")) or {}
	return builders[chart_name](filters.get("currency") or DEFAULT_CURRENCY)


def get_currency_marker(currency: str) -> list[dict]:
	"""Names the currency on the chart. A legend keeps its old text when the filter changes."""
	return [{"label": currency, "value": 0, "options": {"labelPos": "left"}}]


def get_lent_vs_collected(currency: str, weeks: int = 12) -> dict:
	week_starts = [add_days(get_first_day_of_week(today()), -7 * week) for week in reversed(range(weeks))]
	period = (week_starts[0], today(), currency)
	lent, collected = LENT.by_date(*period), COLLECTED.by_date(*period)
	return {
		"labels": [formatdate(start, "dd MMM") for start in week_starts],
		"datasets": [
			{
				"name": _("Lent"),
				"values": [sum_week(lent, start) for start in week_starts],
			},
			{
				"name": _("Collected"),
				"values": [sum_week(collected, start) for start in week_starts],
			},
		],
		"yMarkers": get_currency_marker(currency),
	}


def sum_week(totals_by_date: dict, week_start) -> float:
	week_end = add_days(week_start, 6)
	return sum(amount for day, amount in totals_by_date.items() if week_start <= day <= week_end)


def get_net_profit_by_month(currency: str, months: int = 6) -> dict:
	month_starts = [get_first_day(today(), d_months=-month) for month in reversed(range(months))]
	profits = [MoneySummary(start, get_last_day(start), currency).net_profit for start in month_starts]
	labels = [formatdate(start, "MMM yyyy") for start in month_starts]
	return {
		"labels": labels,
		"datasets": [{"name": _("Net Profit"), "values": profits}],
		"yMarkers": get_currency_marker(currency),
	}


def get_outstanding_by_status(currency: str) -> dict:
	values = [
		total_by_currency("Loan", "outstanding", docstatus=1, status=status).get(currency, 0)
		for status in UNPAID_STATUSES
	]
	return {
		"labels": [f"{_(status)} ({currency})" for status in UNPAID_STATUSES],
		"datasets": [{"name": _("Outstanding"), "values": values}],
	}


def get_loans_by_plan(currency: str) -> dict:
	rows = frappe.get_all(
		"Loan",
		filters={"docstatus": 1, "currency": currency},
		fields=["loan_plan", {"COUNT": "*", "as": "loans"}],
		group_by="loan_plan",
		order_by="loan_plan",
	)
	labels = [row.loan_plan for row in rows]
	return {"labels": labels, "datasets": [{"name": _("Loans"), "values": [row.loans for row in rows]}]}


@manager_only
def get_today_summary() -> dict:
	return {
		"date": today(),
		"sections": [get_today_section(activity) for activity in ACTIVITIES],
		"months": [get_month_comparison(currency) for currency in LendingCountry.currencies()],
	}


def get_today_section(activity) -> dict:
	rows = activity.get_rows(today())
	totals = {}
	for row in rows:
		totals[row["currency"]] = totals.get(row["currency"], 0) + row["amount"]
	return {"label": _(activity.label), "count": len(rows), "totals": totals, "rows": rows}


def get_month_comparison(currency: str) -> dict:
	"""This month to date against the same days of last month."""
	periods = [
		(get_first_day(today()), today(), currency),
		(get_first_day(today(), d_months=-1), add_months(today(), -1), currency),
	]
	return {
		"currency": currency,
		"lent": [LENT.total(*period) for period in periods],
		"collected": [COLLECTED.total(*period) for period in periods],
		"net_profit": [MoneySummary(*period).net_profit for period in periods],
	}
