frappe.query_reports["Commission Summary"] = {
	filters: [
		epasi.currency_filter(),
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.month_start(),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "sales_agent",
			label: __("Sales Agent"),
			fieldtype: "Link",
			options: "Sales Agent",
		},
	],
};
