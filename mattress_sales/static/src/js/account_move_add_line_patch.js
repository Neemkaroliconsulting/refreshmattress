import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { ProductLabelSectionAndNoteOne2Many } from "@account/components/product_label_section_and_note_o2m/product_label_section_and_note_field_o2m";

/**
 * Customer Invoice: clicking "Add a line" opens the same
 * "Select Variant / Lot" popup that the Sale Order uses.
 * "Add a section" / "Add a note" / "Catalog" and all other
 * one2many fields keep the standard Odoo behaviour.
 */
patch(ProductLabelSectionAndNoteOne2Many.prototype, {
    async onAdd({ context, editable } = {}) {
        const root = this.props.record.model.root;
        const isAddLine =
            !context ||
            (typeof context === "string"
                ? !context.includes("default_display_type")
                : !context.default_display_type);
        const isCustomerInvoice =
            this.props.record.resModel === "account.move" &&
            this.props.name === "invoice_line_ids" &&
            ["out_invoice", "out_refund"].includes(root.data.move_type) &&
            root.data.state === "draft";
        if (!isAddLine || !isCustomerInvoice) {
            return super.onAdd({ context, editable });
        }

        const { orm, action, notification } = this.env.services;
        if (!root.data.partner_id) {
            notification.add(_t("Please select a customer first."), { type: "warning" });
            return;
        }
        // save the invoice, then the popup adds the lines
        const saved = await root.save();
        if (!saved) {
            return;
        }
        const wizardAction = await orm.call(
            "account.move",
            "action_open_lot_wizard",
            [[root.resId]]
        );
        await action.doAction(wizardAction, {
            onClose: () => root.load(),
        });
    },
});
