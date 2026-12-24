import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from epasi.epasi.doctype.lending_country.lending_country import validate_lending_currency


class Expense(Document):
	def validate(self):
		validate_lending_currency(self.currency)
		if flt(self.amount) <= 0:
			frappe.throw(_("Amount must be more than zero"))
