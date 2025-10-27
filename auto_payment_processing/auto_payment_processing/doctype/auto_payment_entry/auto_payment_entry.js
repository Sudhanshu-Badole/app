frappe.ui.form.on('Auto Payment Entry', {
    refresh:function(frm){
        // frm.get_field("selected_vouchers").grid.cannot_add_rows = true;
        // frm.page.btn_secondary.hide()

        // frm.fields_dict['staging_vouchers'].grid.wrapper.find('.grid-upload').hide()
        frm.fields_dict['staging_vouchers'].grid.wrapper.find('.grid-add-row').hide();

        // frm.fields_dict['selected_vouchers'].grid.wrapper.find('.grid-upload').hide();
        frm.fields_dict['selected_vouchers'].grid.wrapper.find('.grid-add-row').hide();

        frappe.db.get_single_value("Bank Integration Setting", "enabled").then((value) => {
            if (value == 1 && frm.doc.docstatus == 1 && frm.doc.payment_file_uploaded == 0){
                if (frm.doc.selected_vouchers.length > 0 ) {
                    frm.add_custom_button(
                        __("Generate Payment File"),
                        function () {
                            frappe.confirm(
                                'Are you sure that the allocated amount and the bank account details for the company and party are correct?',
                                function () {
                                    return frappe.call({
                                        method: "auto_payment_processing.auto_payment_processing.doctype.auto_payment_entry.auto_payment_entry.generate_payment_file",
                                        freeze: true,
                                        freeze_message: __("Generation Payment File ..."),
                                        args: {
                                            'name': frm.doc.name
                                        },
                                        callback: function (r) {
                                            console.log(r)
                                            if (r.message) {
                                                frappe.msgprint(`File Generated: <a href="${r.message.file_url}" target="_blank">${r.message.filename}</a><br>Please verify the file.`);
                                            }
                                        },
                                    });
                                }
                            );
                        },
                        __("Bank Integration")
                    );
                }

                if (frm.doc.payment_file){
                    frm.add_custom_button(
                        __("Upload Payment File"),
                        function () {
                            frappe.confirm(
                                '<u><i>Please Note file mentioned in Payment File will get uploaded.</u></i><br><br>Are you sure you have verified the payment file and its details?<br>Is the file ready to be uploaded on the server?',
                                function () {
                                    return frappe.call({
                                        method: "auto_payment_processing.auto_payment_processing.doctype.auto_payment_entry.auto_payment_entry.upload_file",
                                        freeze: true,
                                        freeze_message: __("Uploading Payment File ..."),
                                        args: {
                                            'name': frm.doc.name
                                        },
                                        callback: function (r) {
                                            if (r.message) {
                                                frappe.msgprint(r.message);
                                            }
                                        },
                                    });
                                }
                            );
                        },
                        __("Bank Integration")
                    );
                }
            }
        });
        if (frm.doc.payment_file_uploaded == 1) {
            frm.fields_dict['selected_vouchers'].grid.df.read_only = 1;
            frm.fields_dict['selected_vouchers'].grid.refresh();
        }

        if (frm.doc.pe_creation_status == 'Completed') {
            frm.add_custom_button(__('Download'), function() {
                let data = frm.doc.selected_vouchers;
                if (!data || data.length === 0) {
                    frappe.msgprint(__('No data to download.'));
                    return;
                }
            
                let fieldMap = {
                    "party_type": "Party Type",
                    "party": "Party",
                    "email_id": "Email ID",
                    "mobile_no": "Mobile No.",
                    "voucher_type": "Voucher Type",
                    "voucher_no": "Voucher Number",
                    "posting_date": "Posting Date",
                    "allocated_amount": "Allocated Amount",
                    "payment_status": "Payment Status",
                    "paid_amount": "Paid Amount",
                    "payment_entry": "Payment Entry",
                    "chequereference_no": "UTR No.",
                    "chequereference_date": "Liquidation Date"
                };
            
                let csvContent = "data:text/csv;charset=utf-8,";
                
                let headers = Object.values(fieldMap).join(",") + "\n";
                csvContent += headers;
            
                data.forEach(row => {
                    let rowData = Object.keys(fieldMap).map(field => row[field] || "").join(",");
                    csvContent += rowData + "\n";
                });
            
                let encodedUri = encodeURI(csvContent);
                let link = document.createElement("a");
                link.setAttribute("href", encodedUri);
                link.setAttribute("download", `${frm.doc.name}.csv`);
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            });
        }
        
        
    },
    approve: function(frm) {
        frappe.call({
            method: 'auto_payment_processing.auto_payment_processing.doctype.auto_payment_entry.auto_payment_entry.select_staging_vouchers',
            args: {
                "name": frm.doc.name,
                "items": frm.doc.staging_vouchers
            },
            callback: function(response) {
                console.log(response.message, frm.doc.name);
            }
        });
    }
});
frappe.ui.form.on("Staging Voucher", {
    staging_vouchers_remove: function(frm, cdt, cdn) {
        setTimeout(() => {
            console.log(":::::::::")
            $('div[data-fieldname="staging_vouchers"] .grid-add-row').hide();
            // $('div[data-fieldname="staging_vouchers"] .grid-upload').hide();
        }, 100);
    }
});

frappe.ui.form.on("Selected Vouchers", {
	selected_vouchers_remove(frm, cdt, cdn) {
        setTimeout(() => {
            $('div[data-fieldname="selected_vouchers"] .grid-add-row').hide();
            // $('div[data-fieldname="selected_vouchers"] .grid-upload').hide();
        }, 100);
    }
});
