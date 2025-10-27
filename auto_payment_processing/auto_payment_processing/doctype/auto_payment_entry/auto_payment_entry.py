

import json
import frappe
from frappe.utils.data import now
from frappe.model.document import Document
from erpnext.accounts.utils import get_fiscal_year
# from erpnext.accounts.report.accounts_payable.accounts_payable import execute
from erpnext.selling.report.address_and_contacts.address_and_contacts import get_party_addresses_and_contact, get_party_group
from frappe.utils.file_manager import save_file
from frappe_s3_attachment.controller import S3Operations
# import smbclient
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from datetime import datetime
import csv
import pdfkit
from io import StringIO

class AutoPaymentEntry(Document):
    def validate(self):
        self.get_staging_voucher_total()
        self.get_selected_voucher_total()
            
    def before_update_after_submit(self):
        self.get_selected_voucher_total()
        
    def get_staging_voucher_total(self):
        if self.staging_vouchers:
            total_grand_total, total_outstanding, total_allocated = 0, 0, 0
            for staging in self.staging_vouchers:
                total_grand_total += staging.invoice_grand_total
                total_outstanding += staging.outstanding
                total_allocated += (staging.allocated_amount or 0)
                
            self.staging_total_grand_total = total_grand_total
            self.staging_total_outstanding = total_outstanding
            self.staging_total_allocated = total_allocated
        
    def get_selected_voucher_total(self):
        if self.selected_vouchers:
            total_grand_total, total_outstanding, total_allocated = 0, 0, 0
            for staging in self.selected_vouchers:
                total_grand_total += staging.invoice_grand_total
                total_outstanding += staging.outstanding
                total_allocated += (staging.allocated_amount or 0)
                
            self.selected_total_grand_total = total_grand_total
            self.selected_total_outstanding = total_outstanding
            self.selected_total_allocated = total_allocated

    def before_submit(self):
        self.create_payment_entries() 

        # create_payment_entry(self,self.selected_vouchers)
           
    # def create_payment_entries(self):
    #     # frappe.throw(":::::::::::")
    #     party_dict = {} 
    #     allocated_amount = 0 
    #     for child in self.selected_vouchers:     
    #         # bank_details = frappe.get_value('Company',child.company,'default_bank_account')
    #         # frappe.log_error(bank_details, bank_details)
    #         party = child.get('party')
    #         if party not in party_dict:
    #             party_dict[party] = []

    #         party_dict[party].append({

    #             "reference_doctype": child.get('voucher_type'),
    #             "reference_name": child.get('voucher_no'),
    #             "outstanding_amount": float(child.get('paid_amount')),
    #             # "outstanding_amount": child.get('outstanding'),

    #             "due_date": child.get('due_date'),
    #             # "allocated_amount": child.get('outstanding'),
    #             "allocated_amount":float(child.get('paid_amount')),
    #             "reference_no": child.chequereference_no,
    #             "reference_date":child.chequereference_date,
    #             "account":child.party_account,
    #             "source_exchange_rate":1,
    #             # "paid_from":bank_details
          
    #         })
    #     for party,entries in party_dict.items():
    #         PE = frappe.new_doc('Payment Entry')
    #         PE.payment_type = 'Pay'
    #         PE.party_type = 'Supplier'
    #         PE.party = party
    #         first_entry = entries[0]
    #         PE.branch = child.get('branch')
    #         # PE.company = child.company
    #         PE.paid_from =self.company_account
    #         # PE.paid_from_account_currency = 'INR'
    #         # PE.company_address = first_entry.get('company_address')
    #         PE.paid_to = child.party_account
    #         PE.paid_to_account_currency = frappe.db.get_value("Account", child.party_account, "account_currency") or 'INR'
    #         PE.source_exchange_rate =1
    #         total_outstanding = sum(entry.get('outstanding_amount', 0) or 0 for entry in entries)
    #         PE.paid_amount = total_outstanding
    #         PE.received_amount = total_outstanding
    #         PE.paid_from_account_currency = frappe.db.get_value("Account", child.party_account, "account_currency") or 'INR'
    #         # PE.base_paid_amount = PE.paid_amount
    #         # PE.target_exchange_rate = 2
    #         for entry in entries:
    #             PE.reference_no = entry.get("reference_no")
    #             PE.reference_date = entry.get("reference_date")    
    #             # PE.paid_from = bank_details
    #             PE.source_exchange_rate = 1
    #             allocated_amount =  child.allocated_amount + allocated_amount
    #             PE.received_amount = allocated_amount
    #             PE.append("references", {
    #                 "reference_doctype": entry.get('voucher_type'),
    #                 "reference_name": entry.get('voucher_no'),
    #                 "outstanding_amount" : entry.get('outstanding_amount'),
    #                 "allocated_amount":entry.get('paid_amount'),
    #                 "account": entry.get('account'),
    #                 "due_date": entry.get('due_date')
                    
    #             })
    #             PE.save()
    #             for name in self.selected_vouchers:
    #             # if PE.party == name.party:
    #                 name.update( {
    #                 "doctype": "Selected Vouchers",
    #                 "payment_entry": PE.name,
    #             })
    #     frappe.msgprint("Payment Entries created for selected child table", indicator='green')

    #     if not self.selected_vouchers:
    #         frappe.throw("Please Select at least one staging payment entry")

    def create_payment_entries(self):
        if not self.selected_vouchers:
            frappe.throw("Please select at least one staging payment entry")

        party_dict = {}

        # for child in self.selected_vouchers:
        #     party = child.get('party')
        #     if party not in party_dict:
        #         party_dict[party] = []

        #     party_dict[party].append({
        #         "reference_doctype": child.get('voucher_type'),
        #         "reference_name": child.get('voucher_no'),
        #         "outstanding_amount": float(child.get('paid_amount')),
        #         "due_date": child.get('due_date'),
        #         "allocated_amount": float(child.get('paid_amount')),
        #         "reference_no": child.chequereference_no,
        #         "reference_date": child.chequereference_date,
        #         "account": child.party_account,
        #         "source_exchange_rate": 1,
        #         "branch": child.get('branch')
        #     })
        for child in self.selected_vouchers:
            voucher_type = child.get('voucher_type')
            voucher_no = child.get('voucher_no')
            outstanding_amount = 0
            # outstanding_amount = frappe.db.get_value(voucher_type, voucher_no, "outstanding_amount")
            if frappe.get_meta(voucher_type).has_field("outstanding_amount"):
                outstanding_amount = frappe.db.get_value(voucher_type, voucher_no, "outstanding_amount")
            elif voucher_type == 'Expense Claim':
                outstanding_amount = frappe.db.get_value(voucher_type, voucher_no, "total_sanctioned_amount")
            if not outstanding_amount:
                frappe.throw(f"Could not find outstanding amount for {voucher_type} {voucher_no}")

            if float(child.get('paid_amount')) > outstanding_amount:
                frappe.throw(f"Paid amount {child.get('paid_amount')} exceeds outstanding amount {outstanding_amount} for {voucher_no}")

            party = child.get('party')
            if party not in party_dict:
                party_dict[party] = []

            party_dict[party].append({
                "reference_doctype": voucher_type,
                "reference_name": voucher_no,
                "outstanding_amount": outstanding_amount,
                "due_date": child.get('due_date'),
                "allocated_amount": min(float(child.get('paid_amount')), outstanding_amount),
                "reference_no": child.chequereference_no,
                "reference_date": child.chequereference_date,
                "account": child.party_account,
                "source_exchange_rate": 1,
                "branch": child.get('branch')
            })


        for party, entries in party_dict.items():
            PE = frappe.new_doc('Payment Entry')
            PE.payment_type = 'Pay'
            PE.party_type = self.party_type
            PE.party = party
            first_entry = entries[0]

            PE.branch = first_entry.get('branch')
            PE.paid_from = self.company_account
            PE.paid_to = first_entry.get('account')
            PE.paid_to_account_currency = frappe.db.get_value("Account", first_entry.get('account'), "account_currency") or 'INR'
            PE.source_exchange_rate = 1
            PE.reference_no=first_entry.get('reference_no')
            PE.reference_date = first_entry.get('reference_date')
            total_outstanding = sum(entry.get('allocated_amount', 0) for entry in entries)
            PE.paid_amount = total_outstanding
            PE.received_amount = total_outstanding
            PE.paid_from_account_currency = frappe.db.get_value("Account", self.company_account, "account_currency") or 'INR'

            for entry in entries:
                PE.append("references", {
                    "reference_doctype": entry.get('reference_doctype'),
                    "reference_name": entry.get('reference_name'),
                    "due_date": entry.get('due_date'),
                    "total_amount": entry.get('outstanding_amount'),
                    "outstanding_amount": entry.get('outstanding_amount'),
                    "allocated_amount": entry.get('allocated_amount')
                })
            PE.custom_auto_payment_reference = self.name
            PE.save()
            PE.submit()

            # Linking payment entry back to selected vouchers
            for child in self.selected_vouchers:
                if child.party == party:
                    child.payment_entry = PE.name

        frappe.msgprint("Payment Entries created for selected vouchers.", indicator='green')

     
@frappe.whitelist()
def select_staging_vouchers(name, items):
    try:
        items = json.loads(items)
        doc = frappe.get_doc("Auto Payment Entry", name)
        selected_vouchers = [entry.voucher_no for entry in doc.selected_vouchers]
        entries_added, entries_found, count = False, False, 0
        
        idx = len(doc.selected_vouchers)
        for entry in items:
            if entry.get('__checked') == 1:
                entries_found = True
                if entry.get('allocated_amount') == 0 or entry.get('allocated_amount') < 0:
                    frappe.throw(f'Row #{entry.get("idx")}: <b>Allocated amount</b> cannot be less than or equal to 0.')
                # if not entry.get('beneficiary_bank_account'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Beneficiary Bank Account</b> is missing.')
                # if not entry.get('bank_account_no'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Beneficiary Bank Account No</b> is missing.')
                # if not entry.get('ifsc'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Beneficiary Bank Account IFSC</b> is missing.')
                # if not entry.get('email_id'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Party email id</b> is missing.')
                # if not entry.get('mobile_no'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Party mobile no</b> is missing.')
                # if not entry.get('address'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Party address</b> is missing.')
                # if not entry.get('city'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Party city</b> is missing.')
                # if not entry.get('pin_code'):
                #     frappe.throw(f'Row #{entry.get("idx")}: <b>Party pin code</b> is missing.')
                    
                if entry.get('allocated_amount') > 0:
                    if entry['voucher_no'] not in selected_vouchers:
                        idx += 1
                        count += 1
                        del entry['name']
                        entry['doctype'] = 'Selected Vouchers'
                        entry['parentfield'] = 'selected_vouchers'
                        entry['idx'] = idx
                        doc.append("selected_vouchers", entry)
                        entries_added = True
        
        if not entries_found:
            frappe.msgprint("Select at least one row.", indicator='red')
            return
            
        if entries_added:
            doc.append('activity_list', {
                'date': now(),
                'user': frappe.session.user,
                'subject': f"{count} Staging Vouchers are moved to Selected Vouchers List."
            })
            doc.save()
            frappe.msgprint("Entries Added.", indicator='green')
    except Exception as e:
        frappe.log_error(f"Error in selecting staging vouchers for {doc.name}", frappe.get_traceback())
        # frappe.throw("An error occurred while selecting staging vouchers. Please try again.")

@frappe.whitelist()
def create_staging_vouchers(filters):
    
    if isinstance(filters, str):
        filters = json.loads(filters)
    if not is_job_running("get_accounts_payable_report_data"):
        
        frappe.enqueue(
            run_report,
            queue="long",
            timeout=21000,
            job_name="get_accounts_payable_report_data",
            enqueue_after_commit=True,
            filters=filters
        )
    else:
        frappe.throw(frappe._("Job is already running."))

    # run_report(json.loads(filters))
    # filters = json.loads(filters)
    
    # run_report(filters) 

def run_report(filters):
    from erpnext.accounts.report.accounts_payable.accounts_payable import execute
    try:
        filter_supplier_group = filters.get('supplier_group')
        filters.pop('supplier_group', None)
        
        report_data = execute(filters)[1]
        report_data.sort(key=lambda row: row.get('party') or "")
        
        if not report_data:
            if (filters.get("party_type") and filters.get("party")):
                frappe.throw(
                    frappe._(
                        "No outstanding {0} found for the {1} {2} which qualify the filters you have specified."
                    ).format(
                        frappe._('invoices'), frappe._(filters.get("party_type")).lower(), frappe.bold(filters.get("party"))
                    )
                )
            else:
                frappe.throw(
                        frappe._(
                            "No outstanding found"
                        )
                    )
        party = ''
        if filters.get('party'):
            party = filters.get('party')[0]
        # if (filters.get('party_type') == 'Supplier' and filters.get('supplier_group') and filters.get('supplier_group') not in ['Importer', 'IMA']):
           
        if report_data:
            auto_pe_doc = {
                'doctype': 'Auto Payment Entry',
                'job_run_time': now(),
                'report_date': filters.get('report_date'),
                'company': filters.get('company'),
                # 'cost_center': filters.get('cost_center'),
                # 'finance_book': filters.get('finance_book'),
                'party_account': filters.get('party_account'),
                'ageing_based_on': filters.get('ageing_based_on'),
                'payment_terms_template': filters.get('payment_terms_template'),
                'range': filters.get('range'),
                'party_type': filters.get('party_type'),
                'party': party,
                # 'site': filters.get('site'),
                # 'lob': filters.get('lob'),
                # 'circle': filters.get('circle'),
                'supplier_group': filter_supplier_group,
                'supplier_category': filters.get('supplier_category'),
                # 'group_by_party': filters.get('group_by_party'),
                # 'based_on_payment_terms': filters.get('based_on_payment_terms'),
                # 'show_future_payments': filters.get('show_future_payments'),
                # 'for_revaluation_journals': filters.get('for_revaluation_journals'),
                # 'ignore_accounts': filters.get('ignore_accounts'),
                # 'in_party_currency': filters.get('in_party_currency'),
                # 'handle_employee_advances': filters.get('handle_employee_advances'),
                'branch':filters.get('branch'),
                'business_unit':filters.get('business_unit'),
                'business_division': filters.get('business_division', [None])[0] if filters.get('business_division') else '',
                'child_project':filters.get('child_project'),
                'books_of_accounts':filters.get('books_of_accounts'),
                'fiscal_year': get_fiscal_year().get('name'),
                'company_bank_account': frappe.db.get_value(
                    "Bank Account", {"company": filters.get('company'), "is_company_account": 1, "is_default": 1}
                ),
                'staging_vouchers': [],
                'activity_list': []
            }
            suppliers_in_group = []
            if filter_supplier_group and not filters.get('party') and filters.get('party_type') == 'Supplier':
                parent_group = filter_supplier_group
                
                # Get all child supplier groups (including parent)
                supplier_groups = frappe.get_all(
                    'Supplier Group',
                    filters={
                        'lft': ['>=', frappe.db.get_value('Supplier Group', parent_group, 'lft')],
                        'rgt': ['<=', frappe.db.get_value('Supplier Group', parent_group, 'rgt')],
                    },
                    pluck='name'
                )

                # Get all suppliers in those groups
                suppliers_in_group = frappe.get_all(
                    'Supplier',
                    filters={'supplier_group': ['in', supplier_groups]},
                    pluck='name'
                )
            staging_vouchers = []
            activity_list = []
            for row in report_data:
                # print(f"{frappe.utils.getdate(row.get('due_date')) >= frappe.utils.getdate(filters.get('due_date'))}")
                if filters.get('due_date') and row.get('due_date') and not (frappe.utils.getdate(row.get('due_date')) <= frappe.utils.getdate(filters.get('due_date'))):
                    continue

                if row.get('voucher_type') != 'Purchase Invoice' and row.get('party_type') == 'Supplier':
                    continue

                if row.get('voucher_type') != 'Expense Claim' and row.get('party_type') == 'Employee':
                    continue

                if row.get('party_type') == 'Supplier' and  frappe.db.get_value(row.get('party_type'), row.get('party'), 'supplier_group') in ['Importer', 'IMA']:
                    continue
                
                if row.get('party_type') == 'Supplier' and frappe.db.get_value(row.get('party_type'), row.get('party'), 'on_hold') == 1:
                    continue
                if row.get('party_type') == 'Supplier':
                    current_supplier_group = frappe.db.get_value(row.get('party_type'), row.get('party'), 'supplier_group')
                    if current_supplier_group in ['Importer', 'IMA']:
                        continue

                if suppliers_in_group and row.get('party') not in suppliers_in_group:
                    continue

                if row.get('party_type') == 'Supplier' and row.get('voucher_type') == 'Purchase Invoice':
                    invoice_doc = frappe.get_doc(row.get('voucher_type'), row.get('voucher_no'))
                    # frappe.log_error("Po Type",filters.get('po_type'))
                    # if filters.get('po_type') and invoice_doc.custom_purchase_order_type != filters.get('po_type'):
                    #     continue
                    # Skip if it's a return invoice
                    if invoice_doc.is_return:
                        continue
                    
                    if filters.get('po_type') and invoice_doc.custom_purchase_order_type not in filters.get('po_type'):
                        continue
                    
                    if filters.get('business_division') and invoice_doc.business_division != filters.get('business_division')[0]:
                        continue

                    row['supplier_invoice_no'] = invoice_doc.bill_no
                    row['reconciliation_status'] = invoice_doc.reconciliation_status
                    row['invoice_amount_without_tax'] = invoice_doc.total
                    
                # if row.get('reconciliation_status') == 'Reconciled':
                #     row['allocated_amount'] = row.get('outstanding')
                # elif row.get('reconciliation_status') in ['Unreconciled', 'Not Applicable']:
                #     row['allocated_amount'] = row.get('invoice_amount_without_tax') - row.get('paid')
                row['allocated_amount'] = row.get('outstanding')
                    
                row['beneficiary_bank_account'] = frappe.db.get_value(
                    "Bank Account",
                    {"party_type": row.get('party_type'), "party": row.get('party'), "is_default": 1, "disabled": 0},
                    "name",
                )
                party_group = get_party_group(row.get('party_type')) if row.get('party_type') == 'Supplier' else None
                party_details = get_party_addresses_and_contact(row.get('party_type'), row.get('party'), party_group) if row.get('party_type') == 'Supplier' else None
                if party_details and len(party_details) > 0:
                    row['address'] = party_details[0][2]
                    row['city'] = party_details[0][4]
                    row['pin_code'] = party_details[0][-9]
                    row['email_id'] = party_details[0][-2]
                    row['mobile_no'] = party_details[0][-3]
                    
                # try:
                #     row['lob'] = frappe.db.get_value(row.get('voucher_type'), row.get('voucher_no'), 'lob')
                #     row['circle'] = frappe.db.get_value(row.get('voucher_type'), row.get('voucher_no'), 'circle')
                #     row['site'] = frappe.db.get_value(row.get('voucher_type'), row.get('voucher_no'), 'site')
                # except:
                #     pass
                    
                staging_vouchers.append(row)
                
            activity_list.append({
                'date': now(),
                'user': frappe.session.user,
                'subject': "Auto Payment Entry Created."
            })
            
            auto_pe_doc['staging_vouchers'] = staging_vouchers
            auto_pe_doc['activity_list'] = activity_list
            created_doc = frappe.get_doc(auto_pe_doc).insert(ignore_mandatory=True)
            frappe.msgprint("Auto Payment Entries Created Successfully", indicator='green')
            return 'Success'
    except Exception as e:
        frappe.log_error( "Error in create staging vouchers", frappe.get_traceback())
        frappe.throw("An error occurred while creating staging vouchers. Please try again.")

def is_job_running(job_name: str) -> bool:
	jobs = frappe.db.get_all("RQ Job", filters={"status": ["in", ["started", "queued"]]})
	for x in jobs:
		if x.job_name == job_name:
			return True
	return False

def get_file_name_prefix(company):
    config = frappe.get_single("Bank Integration Setting")
    for item in config.file_names:
        if item.company == company:
            return item.file_name_prefix
    return ''
    
@frappe.whitelist()
def generate_payment_file(name):
    doc = frappe.get_doc("Auto Payment Entry", name)
    try:
        company_abbr = frappe.db.get_value('Company', doc.company, 'abbr')
        content = """Record Identifier|Payment Indicator|SAP Document Number|Vendor / Beneficiary Code|Name of Beneficiary|Instrument Amount|Payment Date|Cheque Number|Debit Account No|Beneficiary Bank A/c No|Beneficiary  Bank IFSC Code|Beneficiary  Bank Name|Beneficiary Mailing Address 1|Beneficiary Mailing Address 2|Beneficiary Mailing Address 3|Beneficiary City|Beneficiary Zip|Print Location|Payable Location|Fiscal Year|Company Code|Email id|Beneficiary  Mobile No\n"""
        for entry in doc.selected_vouchers:
            address1 = entry.address.replace('\n', ' ')[:100]
                              
            entry.unique_cust_ref_no = entry.name[:15]
            row = [
                "I",
                "N",
                entry.unique_cust_ref_no,
                entry.party[:30],
                entry.supplier_name[:150],
                str(entry.allocated_amount),
                doc.payment_date.strftime("%d/%m/%Y"),
                '',
                doc.company_bank_account_no,
                entry.bank_account_no,
                entry.ifsc,
                entry.bank_name,
                address1,
                '',
                '',
                entry.city[:50] or '',
                entry.pin_code[:6] or '',
                '',
                '',
                doc.fiscal_year,
                company_abbr,
                entry.email_id[:100],
                entry.mobile_no
            ]
            content += "|".join(row) + "\n"

        sr_no = doc.name.split('-')[-1]
        filename = f"{get_file_name_prefix(doc.company)}_{doc.payment_date.strftime('%d%m%Y')}_{sr_no}.txt"
        
        if doc.payment_file:
            file_doc_name = frappe.db.get_value('File', {'file_url': doc.payment_file}, 'name')
            frappe.delete_doc("File", file_doc_name)
            
        file_doc = save_file(filename, content.encode(), "Auto Payment Entry", name, is_private=1)

        doc.payment_file = file_doc.file_url
        doc.append('activity_list', {
            'date': now(),
            'user': frappe.session.user,
            'subject': "Payment file generated."
        })
        doc.save()
        return {'file_url': file_doc.file_url, 'filename': filename}
    except:
        doc.append('activity_list', {
            'date': now(),
            'user': frappe.session.user,
            'subject': f"Payment file generation failed. \n\n{frappe.get_traceback()}"
        })
        doc.save()
        frappe.log_error(f"Error in generating payment file for {name}", frappe.get_traceback())
        frappe.msgprint("Failed to generate payment file. Please try again.", indicator="red")

@frappe.whitelist()
def upload_file(name):
    config = frappe.get_single("Bank Integration Setting")
    doc = frappe.get_doc('Auto Payment Entry', name)
    try:
        # SECRET_KEY = b"PkBzrDfrDhAyY0dM"
        SECRET_KEY = config.get_password('encryption_key').encode()
        IV = os.urandom(16)
        
        file_doc = frappe.get_doc("File", {"file_url": doc.payment_file})
        s3_ops = S3Operations()
        
        obj = s3_ops.read_file_from_s3(file_doc.content_hash)
        file_content = obj["Body"].read()

        cipher = Cipher(algorithms.AES(SECRET_KEY), modes.CBC(IV), backend=default_backend())
        encryptor = cipher.encryptor()
        
        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        padded_data = padder.update(file_content) + padder.finalize()
        encrypted_content = encryptor.update(padded_data) + encryptor.finalize()

        server_ip = config.server_ip
        payupload_folder = config.upload_folder
        username = config.username
        password = config.get_password('password')
        remote_path = f"//{server_ip}/{payupload_folder}/{file_doc.file_name.replace('.TXT','.enc').replace('.txt','.enc')}"

        # smbclient.ClientConfig(username=username, password=password)

        # with smbclient.open_file(remote_path, mode="wb") as remote_file:
        #     remote_file.write(encrypted_content)

        file_doc = save_file(file_doc.file_name.replace('.TXT','.enc').replace('.txt','.enc'), encrypted_content, "Auto Payment Entry", doc.name, is_private=1)
        doc.payment_file_uploaded = 1
        
        if file_doc.file_name:
            parts = file_doc.file_name.split('_')
            if len(parts) > 4:
                _temp_name = f"{parts[0]}_LIQCANDNLD_{parts[2]}_{parts[3].replace('.txt', '').replace('.TXT', '')}"
                doc.reverse_mis_file_name = _temp_name
                
        doc.append('activity_list', {
            'date': now(),
            'user': frappe.session.user,
            'subject': f"Encrypted payment file uploaded successfully with name {file_doc.file_name.replace('.TXT','.enc').replace('.txt','.enc')}."
        })
        
        doc.save()
        return f"Encrypted File Uploaded Successfully with name {file_doc.file_name.replace('.TXT','.enc').replace('.txt','.enc')}."
    
    except Exception as e:
        doc.append('activity_list', {
            'date': now(),
            'user': frappe.session.user,
            'subject': f"Encrypted payment file upload failed. \n\n{frappe.get_traceback()}"
        })
        doc.save()
        frappe.log_error(f"Error in uploading encrypted file for {name}", frappe.get_traceback())
        frappe.msgprint("File upload failed. Please check the server connection and try again.", indicator="red")

@frappe.whitelist()
def get_reverse_mis_file():
    auto_pr_entry_list = frappe.db.get_list(
        "Auto Payment Entry",
        filters=[
            ["reverse_mis_file_fetched", "=", 0], 
            ["payment_file_uploaded", "=", 1],
            ["docstatus", "=", 1]
        ],
        fields=["name"]
    )

    for record in auto_pr_entry_list:
        doc = frappe.get_doc('Auto Payment Entry', record.get('name'))
        config = frappe.get_single("Bank Integration Setting")
        try:
            file_content = None
            server_ip = config.server_ip
            payreport_folder = config.receive_folder
            username = config.username
            password = config.get_password('password')
            remote_folder_path = f"//{server_ip}/{payreport_folder}"
            # smbclient.ClientConfig(username=username, password=password)
            
            # files = smbclient.listdir(remote_folder_path)
            # for file_name in files:
            #     if doc.reverse_mis_file_name and file_name.lower().startswith(doc.reverse_mis_file_name.lower()):
            #         file_path = remote_folder_path + '/' + file_name
            #         # with smbclient.open_file(file_path, mode='r') as file:
            #             # file_content = file.read()
                
            #         file_doc = save_file(file_name, file_content, "Auto Payment Entry", doc.name, is_private=1)
            #         doc.reverse_mis_file_fetched = 1
            #         doc.reverse_mis_file = file_doc.file_url
            #         doc.append('activity_list', {
            #             'date': now(),
            #             'user': frappe.session.user,
            #             'subject': f"Reverse MIS file fetched successfully with name {file_name}."
            #         })
                    
            #         doc.save()
            #         return "Reverse MIS file fetched successfully."
            
            doc.append('activity_list', {
                'date': now(),
                'user': frappe.session.user,
                'subject': "Trying to fetch Reverse MIS file, file is not generated yet."
            })
            doc.save()
            return "File is not generated yet."
        except Exception as e:
            doc.append('activity_list', {
                'date': now(),
                'user': frappe.session.user,
                'subject': f"Reverse MIS file fetching failed. \n\n{frappe.get_traceback()}"
            })
            doc.save()
            frappe.log_error(f"Error in fetching reverse MIS file for {record.get('name')}", frappe.get_traceback())
            frappe.msgprint("File fetching failed. Please check the server connection and try again.", indicator="red")

# @frappe.whitelist()
# def create_payment_entries():
#     config = frappe.get_single("Bank Integration Setting")
#     recipients = [item.get("user") for item in config.email_list]
#     auto_pr_entry_list = frappe.db.get_list(
#         "Auto Payment Entry",
#         filters=[
#             ["reverse_mis_file_fetched", "=", 1], 
#             ["pe_creation_status", "!=", "Completed"],
#             ["docstatus", "=", 1]
#         ],
#         fields=["name"]
#     )

#     for record in auto_pr_entry_list:
#             error_msg, total_paid_transactions, success_pe_count = "", 0, 0
#             doc = frappe.get_doc('Auto Payment Entry', record.get('name'))
#         # if doc.reverse_mis_file_fetched and doc.reverse_mis_file and doc.pe_creation_status != 'Completed':
#         #     doc = read_reverse_mis_file(doc)
#             for item in doc.selected_vouchers:
                
#                 # if item.payment_status and (item.payment_status).lower() == 'paid' and not item.payment_entry:
#                 #     total_paid_transactions += 1 
#                 #     try:
#                 #         pe_name = create_payment_entry(doc, item)
#                 #         item.payment_entry = pe_name
#                 #         success_pe_count += 1
#                 #     except:
#                 #         log = frappe.log_error(f"Failed to create PE for voucher {item.voucher_no}", frappe.get_traceback())
#                 #         error_msg = error_msg + '\n' + f"Failed to create PE for voucher <b>{item.voucher_no}</b>, Error log no. <b>{log.name}</b>"
#                 total_paid_transactions += 1
#                 pe_name = create_payment_entry(doc, item)
#                 item.payment_entry = pe_name
#                 success_pe_count += 1 
                
#             if not error_msg and total_paid_transactions == success_pe_count and total_paid_transactions and success_pe_count:
#                 doc.pe_creation_status = "Completed"
#                 doc.append('activity_list', {
#                     'date': now(),
#                     'user': frappe.session.user,
#                     'subject': "Payment Entries created successfully."
#                 })
#             elif total_paid_transactions > success_pe_count and total_paid_transactions and success_pe_count:
#                 doc.pe_creation_status = "Partially Failed"
#                 doc.append('activity_list', {
#                     'date': now(),
#                     'user': frappe.session.user,
#                     'subject': error_msg
#                 })
#             elif total_paid_transactions > 0 and success_pe_count == 0:
#                 doc.pe_creation_status = "Failed"
#                 doc.append('activity_list', {
#                     'date': now(),
#                     'user': frappe.session.user,
#                     'subject': error_msg
#                 })
                
#             doc.save()
            
#             if recipients:
#                 send_internal_mail(doc.name, recipients)
                
#             if config.send_consolidated_mail_to_party:
#                 send_individual_voucher_pdfs(doc.name)
      
def create_payment_entry(doc, selected_voucher):
    pe_doc = {
            'custom_auto_payment_reference': doc.name,
            'party': selected_voucher.party,
            'payment_type': 'Pay',
            'doctype': 'Payment Entry',
            'party_type': selected_voucher.party_type,
            'source_exchange_rate': 1,
            'cost_center': selected_voucher.cost_center,
            'posting_date': frappe.utils.today(),
            'paid_amount': selected_voucher.paid_amount,
            'received_amount': selected_voucher.paid_amount,
            'company': doc.company,
            'bank_account': doc.company_bank_account,
            'paid_from': doc.company_account,
            'paid_from_account_currency': frappe.db.get_value("Account", doc.company_account, "account_currency"),
            'party_bank_account': selected_voucher.beneficiary_bank_account,
            'paid_to': selected_voucher.party_account,
            'paid_to_account_currency': frappe.db.get_value("Account", selected_voucher.party_account, "account_currency"),
            'reference_no': selected_voucher.chequereference_no,
            'reference_date': selected_voucher.chequereference_date,
            'references': [
                {
                    'reference_doctype': selected_voucher.voucher_type,
                    'reference_name': selected_voucher.voucher_no,
                    'allocated_amount':selected_voucher.paid_amount
                }
            ]
        }
    created_doc = frappe.get_doc(
                pe_doc
        ).insert(ignore_permissions=True)
    created_doc.submit()
    return created_doc.name

def read_reverse_mis_file(doc):
    try:
        unique_ref_map = {
            row.unique_cust_ref_no: row
            for row in doc.selected_vouchers
        }
        file_doc = frappe.get_doc("File", {"file_url": doc.reverse_mis_file})
        s3_ops = S3Operations()
        
        obj = s3_ops.read_file_from_s3(file_doc.content_hash)
        file_content = obj["Body"].read()
        file_content = file_content.decode("utf-8")
        
        lines = file_content.split('\n')
        if lines and len(lines) > 0:
            received_data = lines[1:]
            for transaction in received_data:
                fields = transaction.split('|')
                if fields:
                    try:
                        transaction_type = fields[0]
                        beneficiary_code = fields[1]
                        unique_cust_ref_no = fields[2]
                        name_of_beneficiary = fields[3]
                        cheque_no = fields[4]
                        beneficiary_bank_ifsc = fields[5]
                        net_amount = fields[6]
                        payment_date = fields[7]
                        debit_acc_no = fields[8]
                        beneficiary_bank_no = fields[9]
                        fiscal_year = fields[10]
                        company_code = fields[11]
                        print_location = fields[13]
                        beneficiary_email_id = fields[14]
                        payment_ref_no = fields[15]
                        utr_no = fields[16]
                        status = fields[17]
                        rejection_reason = fields[18]
                        liquidation_date = fields[19]
                        
                        selected_voucher = unique_ref_map.get(unique_cust_ref_no)
                        selected_voucher.payment_status = status
                        selected_voucher.paid_amount = float(net_amount)
                        selected_voucher.rejection_reason = rejection_reason
                        selected_voucher.chequereference_no = utr_no
                        selected_voucher.chequereference_date = datetime.strptime(liquidation_date, "%d/%m/%Y").strftime("%Y-%m-%d")
                    except:
                        pass
                          
            doc.append('activity_list', {
                'date': now(),
                'user': frappe.session.user,
                'subject': "Read Reverse MIS file successfully."
            })
            
            # doc.save()
        return doc
    except Exception as e:
        doc.append('activity_list', {
            'date': now(),
            'user': frappe.session.user,
            'subject': f"Reading Reverse MIS file failed. \n\n{frappe.get_traceback()}"
        })
        doc.save()
        frappe.log_error(f"Error in Reading Reverse MIS file for {doc.name}", frappe.get_traceback())
        frappe.msgprint("Reading Reverse MIS file failed. Please check the server connection and try again.", indicator="red")
        return doc
        
def send_internal_mail(docname, recipients):
    doc = frappe.get_doc('Auto Payment Entry', docname)
    field_map = {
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
    }
    
    output = StringIO()
    
    writer = csv.writer(output)
    writer.writerow(field_map.values())

    for row in doc.selected_vouchers:
        writer.writerow([row.get(field, "") for field in field_map.keys()])
    csv_content = output.getvalue()
    output.close()
    
    frappe.sendmail(
        recipients = recipients,
        subject = f"Payment Status: {doc.company} - {doc.name}",
        message = "Please find attached the selected vouchers report.",
        attachments = [{
            "fname": f"{docname}.csv",
            "fcontent": csv_content
        }]
    )
       
def send_individual_voucher_pdfs(docname):
    doc = frappe.get_doc("Auto Payment Entry", docname)
    parties = {}
    for row in doc.selected_vouchers:
        party_name = row.party
        email_id = row.email_id.strip() if row.email_id else None
        
        if not email_id:
            continue

        if party_name not in parties:
            parties[party_name] = {'email': email_id, 
                                   'supplier_name': row.supplier_name or '',
                                   'contact': row.mobile_no, 
                                   'bank_name': row.bank_name,
                                   'paid_amount': row.get('paid_amount'),
                                   'vouchers': []}
        
        parties[party_name]['paid_amount'] = parties.get(party_name).get('paid_amount') + row.get('paid_amount')
        parties[party_name]['vouchers'].append(row)

    emails_sent = 0
    
    for party, data in parties.items():
        html = get_pdf_html(doc, data)
        # pdf_data = pdfkit.from_string(html, False)
        from frappe.utils.pdf import get_pdf
        
        pdf_options = {
			'enable-local-file-access': '',
			'no-stop-slow-scripts': '',
			'javascript-delay': '2000',
			'load-media-error-handling': 'ignore', 
			'page-width': '425mm',
			'page-height': '250mm',
   			'disable-smart-shrinking': ''
		}
        pdf_data = get_pdf(html, options=pdf_options)

        frappe.sendmail(
            recipients=[email_id],
            subject=f"Payment Advice - {party}",
            message=f"Dear {party},<br><br>Please find attached your payment advice.<br><br>Best Regards,<br>Your Finance Team",
            attachments=[{
                "fname": f"Payment_Advice_{party}.pdf",
                "fcontent": pdf_data
            }]
        )
        emails_sent += 1

    print(f"Emails sent to {emails_sent} parties.")

def get_pdf_html(doc, data):
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Payment Advice - {doc.name}</title>
        <style>
            @page {{
                size: 600mm 300mm;
                padding: 2mm;
            }}
            body {{
                font-family: Arial, sans-serif;
                max-width: 1200px !important;
                width: 100% !important;
                margin: 0 auto;
                padding: 5px;
                line-height: 1.6;
            }}
            .header {{
                background-color: #f4f4f4;
                padding: 15px;
                margin-bottom: 20px;
                border: 1px solid #ddd;
            }}
            .header-title {{
                font-size: 18px;
                font-weight: bold;
                margin-bottom: 10px;
            }}
            .header-details {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 10px;
            }}
            .payment-details {{
                margin-bottom: 20px;
            }}
            .invoice-table {{
                width: 100% !important;
                border-collapse: collapse;
                table-layout: fixed;
            }}
            .invoice-table th, .invoice-table td {{
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
                word-wrap: break-word;
            }}
            .invoice-table th {{
                background-color: #f4f4f4;
            }}
            .footer {{
                margin-top: 20px;
                border-top: 1px solid #ddd;
                padding-top: 10px;
            }}
        </style>
    </head>
    <body style="max-width: 1200px !important; width: 100% !important; margin: 0 auto;">
        <div class="header" style="background-color: #f4f4f4; padding: 15px; margin-bottom: 20px; border: 1px solid #ddd;">
            <div class="header-title" style="font-size: 18px; font-weight: bold; margin-bottom: 10px;">PAYMENT ADVICE</div>
            <div class="header-details" style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <div>
                    <strong>Payment Advice No:</strong> {doc.name}<br>
                    <strong>Posting Date:</strong> {doc.payment_date}<br>
                    <strong>Mode of Payment:</strong> Online Transfer
                </div>
                <div>
                    <strong>Party Name:</strong> {data.get('supplier_name')}<br>
                    <strong>Contact:</strong> {data.get('contact')}<br>
                    <strong>Bank:</strong> {data.get('bank_name')}<br>
                    <strong>Email ID:</strong> {data.get('email')}
                </div>
            </div>
        </div>

        <div class="payment-details" style="margin-bottom: 20px;">
            <strong>Paid Amount:</strong> {data.get('paid_amount')}<br>
            <strong>Paid Amount After Tax:</strong> {data.get('paid_amount')}
        </div>

        <table class="invoice-table" style="width: 100% !important; border-collapse: collapse; table-layout: fixed;">
            <thead>
                <tr>
                    <th style="width: 5%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Sr</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Type</th>
                    <th style="width: 15%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Name</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Due Date</th>
                    <th style="width: 15%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Supplier Invoice No</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Telecom Circle</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Cost Center</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Outstanding</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Allocated</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Exchange Gain/Loss</th>
                    <th style="width: 15%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Cheque/Reference No</th>
                    <th style="width: 10%; border: 1px solid #ddd; padding: 8px; background-color: #f4f4f4;">Cheque/Reference Date</th>
                </tr>
            </thead>
            <tbody>
    """
    total_allocated = 0
    for idx, row in enumerate(data.get('vouchers'), 1):
        html += f"""
        <tr>
            <td style="border: 1px solid #ddd; padding: 8px;">{idx}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.voucher_type}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.voucher_no}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.posting_date}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.supplier_invoice_no}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.circle}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.cost_center}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.outstanding}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.allocated_amount}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">₹ 0.00</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.chequereference_no}</td>
            <td style="border: 1px solid #ddd; padding: 8px;">{row.chequereference_date}</td>
        </tr>"""
        total_allocated += row.allocated_amount
            
    html += f"""
            </tbody>
        </table>

        <div class="payment-details" style="margin-bottom: 20px;">
            <strong>Total Taxes and Charges:</strong> ₹ 0.00
        </div>

        <div class="footer" style="margin-top: 20px; border-top: 1px solid #ddd; padding-top: 10px;">
            <strong>Company Bank Account:</strong> {doc.company_bank_account}<br>
            <strong>Bank Account No:</strong> {doc.company_bank_account_no}
        </div>
    </body>
    </html>
    """
    return html
