import frappe


def execute():
	"""Existing loans keep the rate they copied. A rate that a manager changed is kept too."""
	frappe.db.set_value("Loan Plan", {"name": "2 Weeks", "interest_rate": 27}, "interest_rate", 26)
