# Copyright (c) 2025, DAS and contributors
# For license information, please see license.txt

import frappe
import json
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

class ItemPriceControl(Document):
	pass

@frappe.whitelist()
def item_uom_query(doctype, txt, searchfield, start, page_len, filters):
    item_code = filters.get("item_code")

    if not item_code:
        return []

    return frappe.db.sql("""
        SELECT uom.uom
        FROM `tabUOM Conversion Detail` uom
        WHERE uom.parent = %s
          AND uom.uom LIKE %s
        ORDER BY uom.idx
        LIMIT %s OFFSET %s
    """, (
        item_code,
        f"%{txt}%",
        page_len,
        start
    ))

@frappe.whitelist()
def fetch_price_history(item_code, price_list, uom):
    if not item_code or not price_list or not uom:
        return []

    rows = frappe.db.get_all(
        "Item Price Ledger",
        filters={
            "item_code": item_code,
            "price_list": price_list,
            "uom": uom
        },
        fields=[
            "creation",
            "effective_date",
            "old_rate",
            "new_rate",
            "diff",
            "changed_by",
            "event_type",
            "remark"
        ],
        order_by="creation desc"
    )


    return [
        {
            "effective_date": r.effective_date,
            "old_price": r.old_rate,
            "price_difference": r.diff,
            "new_price": r.new_rate,
            "changed_by": r.changed_by,
            "event_type": r.event_type,
            "remark": r.remark
        }
        for r in rows
    ]

@frappe.whitelist()
def get_current_price(item_code, price_list, uom):
    price = frappe.db.get_value(
        "Item Price",
        {
            "item_code": item_code,
            "price_list": price_list,
            "uom": uom
        },
        ["price_list_rate", "modified"],
        as_dict=True
    )

    return {
        "rate": price.price_list_rate if price else 0,
        "modified": price.modified if price else None
    }

@frappe.whitelist()
def apply_price_change(item_code, price_list, uom, price_difference, remark=None):
    if not item_code or not price_list or not uom:
        frappe.throw("Item, Price List, dan UOM wajib diisi")

    diff = flt(price_difference)
    if diff == 0:
        frappe.throw("Price Difference tidak boleh 0")

    item_price = frappe.db.get_value(
        "Item Price",
        {
            "item_code": item_code,
            "price_list": price_list,
            "uom": uom
        },
        "name"
    )

    if item_price:
        doc = frappe.get_doc("Item Price", item_price)
        current_rate = flt(doc.price_list_rate or 0)
        new_rate = current_rate + diff

        if new_rate == current_rate:
            frappe.throw("Harga tidak berubah")

        doc.price_list_rate = new_rate
        doc.save()

    else:
        new_rate = diff

        doc = frappe.get_doc({
            "doctype": "Item Price",
            "item_code": item_code,
            "price_list": price_list,
            "uom": uom,
            "price_list_rate": new_rate
        })
        doc.insert()

    if remark:
        frappe.db.set_value(
            "Item Price Ledger",
            {
                "reference_doctype": "Item Price",
                "reference_docname": doc.name,
                "new_rate": new_rate
            },
            "remark",
            remark,
            update_modified=False
        )

    return {
        "rate": new_rate,
        "item_price": doc.name
    }
