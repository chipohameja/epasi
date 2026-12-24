import frappe
from frappe.tests import IntegrationTestCase

from epasi.setup.install import DEFAULT_CURRENCY, set_default_currency


class TestInstall(IntegrationTestCase):
	def test_currency_is_the_site_default(self):
		frappe.db.set_default("currency", "USD")
		set_default_currency()
		self.assertEqual(frappe.db.get_default("currency"), DEFAULT_CURRENCY)
		self.assertEqual(frappe.db.get_single_value("System Settings", "currency"), DEFAULT_CURRENCY)
