frappe.ui.form.on("Lending Country", {
	setup(frm) {
		// The currency is enabled when the country is saved.
		frm.set_query("currency", () => ({ filters: { include_disabled: 1 } }));
	},
});
