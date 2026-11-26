from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    mattress_serial_id = fields.Many2one(
        "stock.lot", string="Mattress Serial", copy=False,
        domain="[('product_id', '=', product_id), ('mattress_batch_id', '!=', False), ('product_qty', '>', 0)]",
    )
    mattress_batch_id = fields.Many2one(
        "mattress.batch", string="Batch", related="mattress_serial_id.mattress_batch_id", readonly=True,
    )

    @api.onchange("mattress_serial_id")
    def _onchange_mattress_serial_id(self):
        for line in self:
            if line.mattress_serial_id.mattress_batch_id:
                line.price_unit = line.mattress_serial_id.mattress_batch_id.selling_price

    @api.constrains("mattress_serial_id", "product_id", "product_uom_qty", "display_type")
    def _check_mattress_serial(self):
        for line in self:
            serial = line.mattress_serial_id
            if not serial:
                continue
            if line.display_type:
                raise ValidationError(_("A section or note cannot contain a serial number."))
            if serial.product_id != line.product_id:
                raise ValidationError(_("The selected serial does not belong to the product on this line."))
            if line.product_uom_qty != 1:
                raise ValidationError(_("A serial-tracked mattress must have quantity 1 per line."))
