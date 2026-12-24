frappe.ui.form.on("Sales Agent", {
	setup(frm) {
		frm.set_query("currency", "commission_minimums", epasi.lending_currency_query);
	},
	refresh(frm) {
		if (!frm.doc.referral_link) return;
		frm.add_custom_button(__("Copy Referral Link"), () =>
			frappe.utils.copy_to_clipboard(frm.doc.referral_link)
		);
	},
});
