# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from frappe.utils import flt, now_datetime


class ItemPriceLedger(Document):
	pass

def log_item_price_insert(doc, method):
    rate = flt(doc.price_list_rate or 0)

    frappe.get_doc({
        "doctype": "Item Price Ledger",
        "item_code": doc.item_code,
        "price_list": doc.price_list,
        "uom": doc.uom,
        "old_rate": 0,
        "new_rate": rate,
        "diff": rate,
        "changed_by": frappe.session.user,
        "effective_date": doc.creation,
        "reference_doctype": "Item Price",
        "reference_docname": doc.name,
        "event_type": "OPENING"
    }).insert(ignore_permissions=True)


def log_item_price_update(doc, method):
    before = doc.get_doc_before_save()
    if not before:
        return

    old_rate = flt(before.price_list_rate or 0)
    new_rate = flt(doc.price_list_rate or 0)

    if old_rate == new_rate:
        return

    frappe.get_doc({
        "doctype": "Item Price Ledger",
        "item_code": doc.item_code,
        "price_list": doc.price_list,
        "uom": doc.uom,
        "old_rate": old_rate,
        "new_rate": new_rate,
        "diff": new_rate - old_rate,
        "changed_by": frappe.session.user,
        "effective_date": doc.modified,
        "reference_doctype": "Item Price",
        "reference_docname": doc.name,
        "event_type": "CHANGE"
    }).insert(ignore_permissions=True)

