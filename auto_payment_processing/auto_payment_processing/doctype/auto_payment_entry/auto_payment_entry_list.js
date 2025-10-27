frappe.listview_settings['Auto Payment Entry'] = {
    onload: function (listview) {
        // Add custom button to the toolbar
        listview.page.add_inner_button('+ Add Auto Payment Entry', function () {
            const today = frappe.datetime.get_today();
            const fields = [
                { fieldtype: "Section Break" },
                { fieldtype: "Link", label: __("Company"), fieldname: "company", options: "Company", "default": frappe.defaults.get_user_default("Company"), reqd: 1 },
                { fieldtype: "Column Break" },
                { fieldtype: "Date", label: __("Report Date"), fieldname: "report_date", default: frappe.datetime.get_today() },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Link", label: __("Finance Book"), fieldname: "finance_book", options: "Finance Book" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Link", label: __("Cost Center"), fieldname: "cost_center", options: "Cost Center", get_query: () => {
                //     var company = frappe.query_report.get_filter_value("company");
                //     return { filters: { company: company } };
                // }},
                { fieldtype: "Column Break" },
                { fieldtype: "Link", label: __("Payable Account"), fieldname: "party_account", options: "Account"},
            
                { fieldtype: "Section Break" },
                { fieldtype: "Select", label: __("Ageing Based On"), fieldname: "ageing_based_on", options: "Posting Date\nDue Date\nSupplier Invoice Date", default: "Due Date" },
                { fieldtype: "Column Break" },
                { fieldtype: "Data", label: __("Ageing Range"), fieldname: "range", default: "30, 60, 90, 120" },
                { fieldtype: "Column Break" },
                { fieldtype: "Link", label: __("Payment Terms Template"), fieldname: "payment_terms_template", options: "Payment Terms Template" },
            
                { fieldtype: "Section Break" },
                { fieldtype: "Select", label: __("Party Type"), fieldname: "party_type", options: "\nSupplier\nEmployee\nShareholder"},
                { fieldtype: "Column Break" },
                { fieldtype: "Dynamic Link", label: __("Party"), fieldname: "party", options: "party_type"},
                { fieldtype: "Column Break" },
                // { fieldtype: "Link", label: __("Supplier Group"), fieldname: "supplier_group", options: "Supplier Group", depends_on: "eval:doc.party_type == 'Supplier'"},
                // { fieldtype: "Column Break" },
                {
                    fieldtype: "Link",
                    label: __("Supplier Group"),
                    fieldname: "supplier_group",
                    options: "Supplier Group",
                    depends_on: "eval:doc.party_type == 'Supplier'",
                    get_query: function () {
                        return {
                            filters: {
                                name: ["not in", ["Importer", "IMA"]]
                            }
                        };
                    }
                },
                // { fieldtype: "Table MultiSelect", label: __("Po Type"), fieldname: "po_type", options: "Purchase Order Types"},
                {
                    fieldname: "po_type",
                    label: __("Po Type"),
                    fieldtype: "MultiSelectList",
                    options: "Purchase Type",
                    get_data: function(txt) {
                        // 'this' refers to the current filter definition
                        return frappe.db.get_link_options("Purchase Type", txt);
                    }
                    
                },
            
                // { fieldtype: "Section Break" },
                // { fieldtype: "Link", label: __("Site"), fieldname: "site", options: "Site" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Link", label: __("LOB"), fieldname: "lob", options: "LOB" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Link", label: __("Circle"), fieldname: "circle", options: "Circle" },

                { fieldtype: "Section Break" },
                // { fieldtype: "Check", label: __("Group By Supplier"), fieldname: "group_by_party" },
                { fieldtype: "Date", label: __("Due Date"), fieldname: "due_date" },
                { fieldtype: "Column Break" },
                {fieldtype:'Link',label:__('Branch'),fieldname:'branch',options:'Branch'},
                { fieldtype: "Column Break" },
                {fieldtype:'Link',label:__('Business Unit'),fieldname:'business_unit',options:'Business Unit'},
                { fieldtype: "Section Break" },
                
                {fieldtype:'Link',label:__('Business Division'),fieldname:'business_division',options:'Business Division'},
                { fieldtype: "Column Break" },
                {fieldtype:'Link',label:__('Child Project'),fieldname:'child_project',options:'Child Project'},
                { fieldtype: "Column Break" },
                {fieldtype:'Link',label:__('Books of Accounts'),fieldname:'books_of_accounts',options:'Reporting in Books of Accounts'},
                // { fieldtype: "Column Break" },
                // { fieldtype: "Check", label: __("Based On Payment Terms"), fieldname: "based_on_payment_terms" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Check", label: __("Show Future Payments"), fieldname: "show_future_payments" },
                // { fieldtype: "Column business_unitBreak" },
                // { fieldtype: "Check", label: __("Revaluation Journals"), fieldname: "for_revaluation_journals" },
                
                // { fieldtype: "Section Break" },
                // { fieldtype: "Check", label: __("Group by Voucher"), fieldname: "ignore_accounts" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Check", label: __("In Party Currency"), fieldname: "in_party_currency" },
                // { fieldtype: "Column Break" },
                // { fieldtype: "Check", label: __("Handle Employee Advances"), fieldname: "handle_employee_advances" },
                
            ];
            

            frappe.prompt(fields, function (filters) {
                if (filters.party) {
                    filters.party = [filters.party];
                }
                if (filters.branch){
                    filters.branch = [filters.branch];
                }
                if(filters.business_unit){
                    filters.business_unit = [filters.business_unit];
                }
                if(filters.child_project){
                    filters.child_project = [filters.child_project];
                }
                if(filters.books_of_accounts){
                     filters.books_of_accounts = [filters.books_of_accounts];
                }
               if(filters.business_division){
                    filters.business_division = [filters.business_division];
               }
                frappe.msgprint('Staging Payment Entries are getting created for the selected filters.')
                // frappe.flags.allocate_payment_amount = true;
                frappe.call({
                    method: "auto_payment_processing.auto_payment_processing.doctype.auto_payment_entry.auto_payment_entry.create_staging_vouchers",
                    args: {
                        "filters": filters
                    },
                    callback: function (r) {
                        if (r.message == 'Success') {
                            frappe.msgprint('Staging Payment Entries are created for selected filter.')
                            listview.refresh()
                        }
                    }

                });

            }, __("Filters"), __("Run Report and Create Staging PE"));
        }).addClass("btn-primary");
    }
};

function get_party_type_options() {
    let options = [];
    frappe.db.get_list(
        "Party Type", { filters: { "account_type": "Payable" }, fields: ['name'] }
    ).then((res) => {
        res.forEach((party_type) => {
            options.push(party_type.name);
        });
    });
    return options;
}