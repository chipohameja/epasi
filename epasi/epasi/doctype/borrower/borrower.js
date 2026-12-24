frappe.ui.form.on("Borrower", {
	refresh(frm) {
		epasi.add_whatsapp_button(frm);
		show_country_labels(frm);
	},
	country: show_country_labels,
});

async function show_country_labels(frm) {
	if (!frm.doc.country) return;
	const { message: country } = await frappe.db.get_value("Lending Country", frm.doc.country, [
		"identity_label",
		"phone_code",
		"phone_example",
	]);
	frm.set_df_property("nrc_number", "label", __(country.identity_label));
	const example = country.phone_example || country.phone_code;
	frm.set_df_property("whatsapp_number", "description", __("Example: {0}", [example]));
}
