frappe.ui.form.on("Expense", {
	setup(frm) {
		frm.set_query("currency", epasi.lending_currency_query);
	},
});
