frappe.provide("epasi");

epasi.add_whatsapp_button = function (frm) {
	if (frm.is_new() || !frm.doc.whatsapp_number) return;
	frm.add_custom_button(__("Chat on WhatsApp"), () => {
		window.open(`https://wa.me/${frm.doc.whatsapp_number}`, "_blank");
	});
};

epasi.render_photos = function (frm) {
	const attachments = frm.get_docinfo()?.attachments || [];
	const photos = attachments.filter((file) => frappe.utils.is_image_file(file.file_url));
	const thumbnails = photos.map(
		(file) => `<a href="${file.file_url}" target="_blank">
			<img src="${file.file_url}" style="height: 120px; border-radius: 8px; object-fit: cover;">
		</a>`
	);
	frm.get_field("photos_html").$wrapper.html(
		`<div style="display: flex; flex-wrap: wrap; gap: 8px;">${
			thumbnails.join("") || __("No photos")
		}</div>`
	);
};

epasi.lending_currency_query = function () {
	return {
		query: "epasi.epasi.doctype.lending_country.lending_country.search_lending_currencies",
	};
};

epasi.currency_filter = function () {
	return {
		fieldname: "currency",
		label: __("Currency"),
		fieldtype: "Link",
		options: "Currency",
		default: "ZMW",
		reqd: 1,
		get_query: epasi.lending_currency_query,
	};
};
