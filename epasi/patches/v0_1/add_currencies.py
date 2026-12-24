import frappe

from epasi.epasi.doctype.lending_country.lending_country import DEFAULT_COUNTRY, DEFAULT_CURRENCY
from epasi.setup.install import create_lending_countries

CURRENCY_DOCTYPES = (
	"Loan Plan",
	"Loan Application",
	"Loan",
	"Loan Repayment",
	"Collateral",
	"Commission",
	"Expense",
)
REMOVED_CARDS = (
	"Overdue Amount",
	"Total Outstanding",
	"Lent This Month",
	"Collected This Month",
	"Net Profit This Month",
	"Unpaid Commissions",
	"Commission Paid This Month",
)


def execute():
	create_lending_countries()
	for doctype in CURRENCY_DOCTYPES:
		fill_empty(doctype, "currency", DEFAULT_CURRENCY)
	fill_empty("Borrower", "country", DEFAULT_COUNTRY)
	for borrower in frappe.get_all("Borrower", pluck="name"):
		frappe.get_doc("Borrower", borrower).update_totals()
	move_agent_minimums()
	for card in REMOVED_CARDS:
		frappe.delete_doc("Number Card", card, ignore_missing=True, force=True)


def fill_empty(doctype: str, fieldname: str, value: str):
	frappe.db.set_value(doctype, {fieldname: ["is", "not set"]}, fieldname, value, update_modified=False)


def move_agent_minimums():
	if not frappe.db.has_column("Sales Agent", "minimum_principal"):
		return
	for name, minimum in frappe.db.sql("select name, minimum_principal from `tabSales Agent`"):
		agent = frappe.get_doc("Sales Agent", name)
		if not agent.commission_minimums:
			agent.append("commission_minimums", {"currency": DEFAULT_CURRENCY, "minimum_principal": minimum})
			agent.update_child_table("commission_minimums")
		agent.update_commission_totals()
