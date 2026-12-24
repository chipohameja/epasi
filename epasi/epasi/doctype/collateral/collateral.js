frappe.ui.form.on("Collateral", {
	setup(frm) {
		frm.set_query("currency", epasi.lending_currency_query);
	},
	refresh(frm) {
		epasi.render_photos(frm);
	},
});
