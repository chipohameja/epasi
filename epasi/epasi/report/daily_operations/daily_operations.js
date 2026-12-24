frappe.query_reports["Daily Operations"] = {
	filters: [
		epasi.currency_filter(),
		{
			fieldname: "date",
			label: __("Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
	],
};
