import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from epasi.api import dashboard
from epasi.epasi.doctype.commission.test_commission import make_agent_loan, repay_in_full
from epasi.tests.utils import make_application, make_expense, make_loan, make_loan_plan, make_repayment


def card_values() -> dict:
	cards = [
		"get_pending_applications",
		"get_reviews_awaiting_approval",
		"get_loans_due_today",
		"get_overdue_loans",
	]
	return {name: getattr(dashboard, name)()["value"] for name in cards}


def money_values(currency: str = "ZMW") -> dict:
	return {row["label"]: row["values"][currency] for row in dashboard.get_money_table()["rows"]}


def get_change(before: dict, after: dict) -> dict:
	return {name: value - before[name] for name, value in after.items() if value != before[name]}


class TestDashboardCards(IntegrationTestCase):
	def test_cards_follow_loans(self):
		before = card_values()
		make_application(status="Pending")
		make_loan(principal=2000, disbursement_date=add_days(today(), -20)).submit()
		change = get_change(before, card_values())
		self.assertEqual(change, {"get_pending_applications": 1, "get_overdue_loans": 1})

	def test_money_table_follows_loans_repayments_and_expenses(self):
		before = money_values()
		current = make_loan(principal=1000)
		current.submit()
		make_loan(principal=2000, disbursement_date=add_days(today(), -40)).submit()
		make_repayment(current.name, 300)
		make_expense(50)
		expected = {
			"Total Outstanding": 1260 - 300 + 2520,
			"Overdue Amount": 2520,
			"Lent This Month": 1000,
			"Collected This Month": 300,
			"Net Profit This Month": 260 - 50,
		}
		self.assertEqual(get_change(before, money_values()), expected)

	def test_money_table_keeps_currencies_apart(self):
		kwacha, rand = money_values("ZMW"), money_values("ZAR")
		loan = make_loan(make_loan_plan().name, 1000)
		loan.submit()
		make_repayment(loan.name, 400)
		make_expense(100, currency="ZAR")
		expected = {
			"Total Outstanding": 900,
			"Lent This Month": 1000,
			"Collected This Month": 400,
			"Net Profit This Month": 200,
		}
		self.assertEqual(get_change(rand, money_values("ZAR")), expected)
		self.assertEqual(money_values("ZMW"), kwacha)

	def test_commission_figures(self):
		loan = make_agent_loan()
		repay_in_full(loan)
		before = money_values()
		frappe.get_doc("Commission", {"loan": loan.name}).mark_paid()
		expected = {
			"Unpaid Commissions": -720,
			"Commission Paid This Month": 720,
			"Net Profit This Month": -720,
		}
		self.assertEqual(get_change(before, money_values()), expected)

	def test_loan_due_today(self):
		before = dashboard.get_loans_due_today()["value"]
		make_loan(disbursement_date=add_days(today(), -14)).submit()
		self.assertEqual(dashboard.get_loans_due_today()["value"], before + 1)

	def test_guest_is_refused(self):
		frappe.set_user("Guest")
		try:
			self.assertRaises(frappe.PermissionError, dashboard.get_overdue_loans)
		finally:
			frappe.set_user("Administrator")


class TestDashboardCharts(IntegrationTestCase):
	def test_lent_vs_collected_has_twelve_weeks(self):
		before = dashboard.get_chart("Lent vs Collected")
		loan = make_loan(principal=1000)
		loan.submit()
		make_repayment(loan.name, 100)
		after = dashboard.get_chart("Lent vs Collected")
		self.assertEqual(len(after["labels"]), 12)
		lent, collected = (
			after["datasets"][i]["values"][-1] - before["datasets"][i]["values"][-1] for i in (0, 1)
		)
		self.assertEqual((lent, collected), (1000, 100))

	def test_net_profit_by_month_ends_with_this_month(self):
		before = dashboard.get_chart("Net Profit by Month")["datasets"][0]["values"]
		make_expense(80)
		after = dashboard.get_chart("Net Profit by Month")["datasets"][0]["values"]
		self.assertEqual((len(after), after[-1] - before[-1]), (6, -80))

	def test_outstanding_by_status_and_loans_by_plan(self):
		before = dashboard.get_chart("Outstanding by Status")["datasets"][0]["values"]
		plans = dashboard.get_chart("Loans by Plan")
		plan_count = dict(zip(plans["labels"], plans["datasets"][0]["values"], strict=True)).get("1 Month", 0)
		make_loan("1 Month", disbursement_date=add_days(today(), -40)).submit()
		after = dashboard.get_chart("Outstanding by Status")["datasets"][0]["values"]
		self.assertEqual(after[1] - before[1], 1400)
		plans = dashboard.get_chart("Loans by Plan")
		self.assertEqual(
			dict(zip(plans["labels"], plans["datasets"][0]["values"], strict=True))["1 Month"], plan_count + 1
		)

	def test_chart_shows_only_the_chosen_currency(self):
		make_loan(make_loan_plan().name, 1000).submit()
		plans = dashboard.get_chart("Loans by Plan", filters='{"currency": "ZAR"}')["labels"]
		self.assertIn("2 Weeks (ZAR)", plans)
		self.assertNotIn("2 Weeks (ZAR)", dashboard.get_chart("Loans by Plan")["labels"])
		chart = dashboard.get_chart("Lent vs Collected", filters={"currency": "ZAR"})
		self.assertEqual(chart["yMarkers"][0]["label"], "ZAR")

	def test_unknown_chart_is_rejected(self):
		self.assertRaises(frappe.ValidationError, dashboard.get_chart, "Nope")


class TestTodaySummary(IntegrationTestCase):
	def test_lists_todays_activity(self):
		loan = make_loan(principal=1000)
		loan.submit()
		make_repayment(loan.name, 200)
		expense = make_expense(25)
		summary = dashboard.get_today_summary()
		sections = {section["label"]: section for section in summary["sections"]}
		self.assertIn(loan.name, [row["document"] for row in sections["Disbursement"]["rows"]])
		self.assertIn(expense.name, [row["document"] for row in sections["Expense"]["rows"]])
		self.assertEqual([month["currency"] for month in summary["months"]][:2], ["ZMW", "ZAR"])
		self.assertIn("ZMW", sections["Disbursement"]["totals"])
