import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import today

from epasi.api.partner import PartnerSummary
from epasi.api.public import get_lending_countries, get_loan_plans, submit_application, submit_review
from epasi.epasi.doctype.commission.test_commission import get_commission, repay_in_full
from epasi.epasi.report.commission_summary import commission_summary
from epasi.epasi.report.daily_operations import daily_operations
from epasi.epasi.report.outstanding_loans import outstanding_loans
from epasi.epasi.report.profit_summary import profit_summary
from epasi.patches.v0_1 import add_currencies, lower_two_week_rate
from epasi.tests.utils import (
	make_application,
	make_expense,
	make_loan,
	make_loan_plan,
	make_photo,
	make_repayment,
	make_sales_agent,
)

ZAR_PLAN = "2 Weeks (ZAR)"


def make_zar_loan(principal: float = 1000, **fields):
	loan = make_loan(ZAR_PLAN, principal, **fields)
	loan.submit()
	return loan


class CurrencyTestCase(IntegrationTestCase):
	def setUp(self):
		make_loan_plan(ZAR_PLAN)
		self.addCleanup(frappe.set_user, "Administrator")


class TestZarLoan(CurrencyTestCase):
	def test_currency_follows_loan_from_application_to_collateral(self):
		application = frappe.get_doc("Loan Application", make_application(ZAR_PLAN))
		loan = frappe.get_doc("Loan", application.create_loan())
		loan.submit()
		repayment = make_repayment(loan.name, loan.outstanding)
		collateral = frappe.get_doc("Collateral", {"loan": loan.name})
		for document in (application, loan, repayment, collateral):
			self.assertEqual(document.currency, "ZAR", document.doctype)
		self.assertEqual(loan.reload().status, "Closed")

	def test_plan_currency_cannot_change(self):
		plan = frappe.get_doc("Loan Plan", ZAR_PLAN)
		plan.currency = "ZMW"
		self.assertRaises(frappe.CannotChangeConstantError, plan.save)

	def test_borrower_totals_stay_apart(self):
		loan = make_zar_loan(1000)
		make_loan(principal=500).submit()
		totals = frappe.get_doc("Borrower", loan.borrower).currency_totals
		self.assertEqual(
			[(row.currency, row.total_borrowed, row.total_outstanding) for row in totals],
			[("ZMW", 500, 630), ("ZAR", 1000, 1300)],
		)


class TestZarApplicant(CurrencyTestCase):
	def apply(self, whatsapp_number: str = "082 123 4567", loan_plan: str = ZAR_PLAN) -> str:
		frappe.set_user("Guest")
		return submit_application("Thandi Nkosi", whatsapp_number, loan_plan, 1000, [make_photo()])["name"]

	def test_plan_gives_country_and_phone_code(self):
		application = frappe.get_doc("Loan Application", self.apply())
		self.assertEqual((application.currency, application.borrower), ("ZAR", "27821234567"))
		self.assertEqual(frappe.db.get_value("Borrower", application.borrower, "country"), "South Africa")

	def test_existing_borrower_keeps_country(self):
		self.apply("0972000501", "2 Weeks")
		self.apply("+260 972 000 501")
		self.assertEqual(frappe.db.get_value("Borrower", "260972000501", "country"), "Zambia")

	def test_review_matches_local_number(self):
		application = self.apply()
		review = submit_review(application, "0821234567", 5, "Quick and clear.")["name"]
		self.assertEqual(frappe.db.get_value("Review", review, "borrower"), "27821234567")

	def test_guest_sees_countries_and_plan_currency(self):
		frappe.set_user("Guest")
		countries = {country.name: country.currency for country in get_lending_countries()}
		self.assertEqual(countries["South Africa"], "ZAR")
		self.assertEqual({plan.name: plan.currency for plan in get_loan_plans()}[ZAR_PLAN], "ZAR")


class TestZarCommission(CurrencyTestCase):
	def make_agent(self, **minimums) -> str:
		rows = [{"currency": currency, "minimum_principal": value} for currency, value in minimums.items()]
		return make_sales_agent(commission_minimums=rows).name

	def test_no_minimum_means_no_commission(self):
		agent = self.make_agent(ZMW=0)
		loan = make_zar_loan(20000, sales_agent=agent)
		agent_doc = frappe.get_doc("Sales Agent", agent)
		agent_doc.append("commission_minimums", {"currency": "ZAR", "minimum_principal": 0})
		agent_doc.save()
		repay_in_full(loan)
		self.assertIsNone(get_commission(loan))
		later = make_zar_loan(1000, sales_agent=agent)
		repay_in_full(later)
		self.assertEqual(get_commission(later).amount, 45)

	def test_kwacha_loans_do_not_count_towards_rand_minimum(self):
		agent = self.make_agent(ZMW=0, ZAR=5000)
		make_loan(principal=10000, sales_agent=agent).submit()
		first = make_zar_loan(4000, sales_agent=agent)
		repay_in_full(first)
		self.assertIsNone(get_commission(first))
		make_zar_loan(1000, sales_agent=agent)
		self.assertEqual(get_commission(first).amount, 180)

	def test_paid_commission_is_a_rand_expense(self):
		agent = self.make_agent(ZAR=0)
		loan = make_zar_loan(1000, sales_agent=agent)
		repay_in_full(loan)
		commission = frappe.get_doc("Commission", {"loan": loan.name})
		commission.mark_paid()
		self.assertEqual(frappe.db.get_value("Expense", commission.expense, "currency"), "ZAR")
		totals = [{"currency": "ZAR", "earned": 45, "paid": 45, "unpaid": 0}]
		self.assertEqual(PartnerSummary(agent).get_totals(), totals)

	def test_new_agent_gets_a_kwacha_minimum(self):
		agent = make_sales_agent(commission_minimums=[])
		self.assertEqual(agent.get_commission_terms("ZMW"), (15, 0))
		self.assertEqual(agent.get_commission_terms("ZAR"), (0, 0))

	def test_one_minimum_for_each_currency(self):
		rows = [{"currency": "ZAR", "minimum_principal": value} for value in (1, 2)]
		self.assertRaises(frappe.ValidationError, make_sales_agent, commission_minimums=rows)


class TestReportsByCurrency(CurrencyTestCase):
	def test_reports_show_one_currency(self):
		loan = make_zar_loan(1000, disbursement_date="2021-08-01")
		make_repayment(loan.name, 400, payment_date="2021-08-02")
		make_expense(100, "2021-08-02", currency="ZAR")
		make_expense(70, "2021-08-02")
		period = {"from_date": "2021-08-01", "to_date": "2021-08-31"}
		self.assertEqual(self.get_net_profit(currency="ZAR", **period), 200)
		self.assertEqual(self.get_net_profit(**period), -70)
		daily = daily_operations.execute({"date": "2021-08-02", "currency": "ZAR"})[1]
		self.assertEqual([row["amount"] for row in daily], [400, 100])
		self.assertIn(loan.name, [row.name for row in outstanding_loans.execute({"currency": "ZAR"})[1]])
		self.assertNotIn(loan.name, [row.name for row in outstanding_loans.execute()[1]])

	def test_commission_summary_shows_one_currency(self):
		agent = make_sales_agent(commission_minimums=[{"currency": "ZAR", "minimum_principal": 0}]).name
		repay_in_full(make_zar_loan(1000, sales_agent=agent))
		filters = {"from_date": today(), "to_date": today(), "sales_agent": agent}
		self.assertEqual(commission_summary.execute(filters)[1], [])
		self.assertEqual(commission_summary.execute({**filters, "currency": "ZAR"})[1][0]["earned"], 45)

	def get_net_profit(self, **filters) -> float:
		return profit_summary.execute(filters)[4][-1]["value"]


class TestAddCurrenciesPatch(IntegrationTestCase):
	def test_old_records_become_kwacha(self):
		loan = make_loan(principal=500)
		loan.submit()
		frappe.db.set_value("Loan", loan.name, "currency", None)
		frappe.db.set_value("Borrower", loan.borrower, "country", None)
		add_currencies.execute()
		self.assertEqual(frappe.db.get_value("Loan", loan.name, "currency"), "ZMW")
		borrower = frappe.get_doc("Borrower", loan.borrower)
		self.assertEqual((borrower.country, borrower.currency_totals[0].currency), ("Zambia", "ZMW"))


class TestLowerTwoWeekRatePatch(IntegrationTestCase):
	def test_only_the_old_rate_changes(self):
		self.addCleanup(frappe.db.set_value, "Loan Plan", "2 Weeks", "interest_rate", 26)
		for old, new in ((27, 26), (22, 22)):
			frappe.db.set_value("Loan Plan", "2 Weeks", "interest_rate", old)
			lower_two_week_rate.execute()
			self.assertEqual(frappe.db.get_value("Loan Plan", "2 Weeks", "interest_rate"), new)
