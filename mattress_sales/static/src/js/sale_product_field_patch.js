import { SaleOrderLineProductField } from "@sale/js/sale_product_field/sale_product_field";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

/**
 * When a product having variants (colour / size ...) is selected on a sale order
 * line, Odoo opens the "Configure your product" popup. Here that step is replaced
 * by the "Select Variant / Lot" popup, which shows every variant with its lots,
 * location, available qty, age, MRP and net price.
 *
 * Single variant products and the "Edit configuration" button keep the standard
 * Odoo behaviour.
 */
patch(SaleOrderLineProductField.prototype, {
    async _openProductConfigurator({ edit = false, selectedComboItems = [], data } = {}) {
        if (edit || selectedComboItems.length || !data || data.product_id || data.is_combo) {
            return super._openProductConfigurator({ edit, selectedComboItems, data });
        }

        const record = this.props.record;
        const root = record.model.root;
        const templateId = record.data.product_template_id && record.data.product_template_id.id;
        // Raw services: this field component is destroyed when the line is removed below.
        const { orm, action, notification } = this.env.services;

        if (!root.data.partner_id) {
            notification.add(_t("Please select a customer first."), { type: "warning" });
            this._getOrderLines().delete(record);
            return;
        }

        // The half filled line is removed, the order is saved and the popup adds the lines.
        this._getOrderLines().delete(record);
        const saved = await root.save();
        if (!saved) {
            return;
        }
        const wizardAction = await orm.call(
            "sale.order",
            "action_open_lot_wizard",
            [[root.resId]],
            { context: { default_product_tmpl_id: templateId } }
        );
        await action.doAction(wizardAction, {
            onClose: () => root.load(),
        });
    },
});