from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    mattress_serial_id = fields.Many2one(
        "stock.lot", string="Mattress Serial",
        domain="[('product_id', '=', product_id), ('mattress_article_id', '!=', False)]",
        copy=False,
    )
    mattress_article_id = fields.Many2one(
        "mattress.article", related="mattress_serial_id.mattress_article_id",
        string="Article", store=True, readonly=True,
    )
    mattress_mrp = fields.Monetary(
        related="mattress_serial_id.mattress_mrp", string="Serial MRP",
        currency_field="currency_id", readonly=True,
    )

    @api.onchange("mattress_serial_id")
    def _onchange_mattress_serial_id(self):
        for line in self:
            if line.mattress_serial_id:
                line.product_id = line.mattress_serial_id.product_id
                line.product_uom = line.product_id.uom_id
                line.product_uom_qty = 1.0
                line.price_unit = line.mattress_serial_id.mattress_selling_price

    @api.constrains("mattress_serial_id", "product_id", "product_uom_qty")
    def _check_mattress_serial(self):
        for line in self:
            if line.mattress_serial_id:
                if line.mattress_serial_id.product_id != line.product_id:
                    raise ValidationError(_("Selected serial does not match the sales product."))
                if line.product_uom_qty != 1:
                    raise ValidationError(_("A serial-tracked mattress must have quantity 1 per sales line."))
                if line.display_type:
                    raise ValidationError(_("A section or note cannot contain a mattress serial."))
