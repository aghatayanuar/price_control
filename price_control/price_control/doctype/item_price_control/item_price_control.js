frappe.ui.form.on("Item Price Control", {
    onload(frm) {
        frm.set_query("uom", () => {
            if (!frm.doc.item_code) return {};
            return {
                query: "price_control.price_control.doctype.item_price_control.item_price_control.item_uom_query",
                filters: {
                    item_code: frm.doc.item_code
                }
            };
        });
    },
    refresh(frm){
        frm.disable_save();
    },
    item_code(frm) {
        if (!frm.doc.item_code) {
            frm.set_value("uom", "");
            frm.clear_table("price_change_history");
            frm.refresh_field("price_change_history");
            return;
        }

        frappe.db.get_value("Item", frm.doc.item_code, "stock_uom")
            .then(r => {
                if (r.message?.stock_uom && !frm.doc.uom) {
                    frm.set_value("uom", r.message.stock_uom);
                }
            });

        frm.events.refresh_price_context(frm);
    },

    price_list(frm) {
        frm.events.refresh_price_context(frm);
    },

    uom(frm) {
        frm.set_value("price_difference", 0);
        frm.events.refresh_price_context(frm);
    },

    refresh_price_context(frm) {
        frm.set_value("price_difference", 0);

        frm.events.fetch_current_price(frm);
        frm.events.load_price_history(frm);
    },

    fetch_current_price(frm) {
        if (!frm.doc.item_code || !frm.doc.price_list || !frm.doc.uom) {
            frm.set_value("current_rate", 0);
            frm.set_value("last_update_on", "");
            frm.events.calculate_new_rate(frm);
            return;
        }

        frappe.call({
            method: "price_control.price_control.doctype.item_price_control.item_price_control.get_current_price",
            args: {
                item_code: frm.doc.item_code,
                price_list: frm.doc.price_list,
                uom: frm.doc.uom
            },
            callback(r) {
                frm.set_value("current_rate", r.message?.rate || 0);
                frm.set_value("last_update_on", r.message?.modified || "");

                frm.events.calculate_new_rate(frm);
            }
        });
    },

    load_price_history(frm, after_load = null) {
        if (!frm.doc.item_code || !frm.doc.price_list || !frm.doc.uom) {
            frm.clear_table("price_change_history");
            frm.refresh_field("price_change_history");
            if (after_load) after_load();
            return;
        }

        frappe.call({
            method: "price_control.price_control.doctype.item_price_control.item_price_control.fetch_price_history",
            args: {
                item_code: frm.doc.item_code,
                price_list: frm.doc.price_list,
                uom: frm.doc.uom
            },
            callback(r) {
                frm.clear_table("price_change_history");

                (r.message || []).forEach(row => {
                    let d = frm.add_child("price_change_history");
                    d.effective_date = row.effective_date;
                    d.old_price = row.old_price;
                    d.price_difference = row.price_difference;
                    d.new_price = row.new_price;
                    d.changed_by = row.changed_by;
                    d.remark = row.remark;
                });

                frm.refresh_field("price_change_history");

                if (after_load) after_load();
            }
        });
    },
    price_difference(frm) {
        frm.events.calculate_new_rate(frm);
    },
    calculate_new_rate(frm) {
        const current = frm.doc.current_rate || 0;
        const diff = frm.doc.price_difference || 0;
        frm.set_value("new_rate", current + diff);
    },
    apply_price_change(frm) {
        if (!frm.doc.item_code || !frm.doc.price_list || !frm.doc.uom) {
            frappe.msgprint("Item, Price List, dan UOM wajib diisi");
            return;
        }

        if (!frm.doc.price_difference) {
            frappe.msgprint("Price Difference tidak boleh 0");
            return;
        }

        frappe.confirm(
            `Apply perubahan harga menjadi ${frm.doc.new_rate}?`,
            () => {
                frappe.call({
                    method: "price_control.price_control.doctype.item_price_control.item_price_control.apply_price_change",
                    args: {
                        item_code: frm.doc.item_code,
                        price_list: frm.doc.price_list,
                        uom: frm.doc.uom,
                        price_difference: frm.doc.price_difference,
                        remark: frm.doc.remark
                    },
                    freeze: true,
                    callback(r) {
                        frappe.show_alert("Harga berhasil diperbarui");

                        frm.set_value("price_difference", 0);
                        frm.set_value("remark", "");

                        frm.events.refresh_price_context(frm);

                        frm.events.load_price_history(frm, () => {
                            if (frm.is_dirty()) {
                                frm.save();
                            }
                        });
                    }
                });
            }
        );
    }

});

