import frappe
from frappe.tests import IntegrationTestCase

from epasi.epasi.doctype.lending_country.lending_country import LendingCountry
from epasi.tests.utils import make_expense, make_loan_plan


class TestLendingCountry(IntegrationTestCase):
	def test_default_currency_comes_first(self):
		self.assertEqual(LendingCountry.currencies()[:2], ["ZMW", "ZAR"])

	def test_country_shows_only_with_an_active_plan(self):
		frappe.db.set_value("Loan Plan", {"currency": "ZAR"}, "is_active", 0)
		self.assertNotIn("South Africa", [country.name for country in LendingCountry.with_active_plans()])
		make_loan_plan()
		names = [country.name for country in LendingCountry.with_active_plans()]
		self.assertEqual(names[:2], ["Zambia", "South Africa"])

	def test_currency_without_country_is_refused(self):
		self.assertRaises(frappe.ValidationError, make_loan_plan, "Euro Plan", "EUR")
		self.assertRaises(frappe.ValidationError, make_expense, 50, currency="EUR")

	def test_manager_can_add_a_country(self):
		frappe.get_doc(
			doctype="Lending Country",
			country="Botswana",
			currency="BWP",
			phone_code="+267",
			identity_label="Omang number",
		).insert()
		self.assertEqual(frappe.db.get_value("Lending Country", "Botswana", "phone_code"), "267")
		self.assertTrue(frappe.db.get_value("Currency", "BWP", "enabled"))
		self.assertEqual(make_loan_plan("Pula Plan", "BWP").currency, "BWP")

	def test_country_with_plans_cannot_be_deleted(self):
		make_loan_plan()
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Lending Country", "South Africa")
