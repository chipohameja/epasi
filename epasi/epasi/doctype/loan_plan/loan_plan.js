frappe.ui.form.on("Loan Plan", {
	setup(frm) {
		frm.set_query("currency", epasi.lending_currency_query);
	},
});
