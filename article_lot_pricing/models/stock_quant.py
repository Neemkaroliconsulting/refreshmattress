from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    article_no = fields.Char(
        string="Article No.", related="product_id.product_tmpl_id.article_no",
        store=True, readonly=True, index=True,
    )
    lot_price = fields.Float(
        string="Lot Price", related="lot_id.lot_price",
        digits="Product Price", store=True, readonly=True,
    )
    lot_value = fields.Float(
        string="Value", compute="_compute_lot_value", store=True,
        digits="Product Price",
    )

    @api.depends("quantity", "lot_price")
    def _compute_lot_value(self):
        for quant in self:
            quant.lot_value = quant.quantity * quant.lot_price
