from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    article_no = fields.Char(
        string="Article No.", related="product_id.product_tmpl_id.article_no",
        store=True, readonly=True, index=True,
    )
    lot_price = fields.Float(
        string="MRP", related="lot_id.lot_price",
        digits="Product Price", store=True, readonly=True,
    )
    lot_cost = fields.Float(
        string="Cost Price", related="lot_id.lot_cost",
        digits="Product Price", store=True, readonly=True,
    )
    available_qty = fields.Float(
        string="Available Qty", compute="_compute_available_qty", store=True,
        digits="Product Unit",
        help="On hand minus reserved. Updates as soon as a delivery reserves stock.",
    )
    mrp_value = fields.Float(
        string="Value", compute="_compute_mrp_value", store=True,
        digits="Product Price",
        help="Available Qty x MRP",
    )

    @api.depends("quantity", "reserved_quantity")
    def _compute_available_qty(self):
        for quant in self:
            quant.available_qty = quant.quantity - quant.reserved_quantity

    @api.depends("available_qty", "lot_price")
    def _compute_mrp_value(self):
        for quant in self:
            quant.mrp_value = quant.available_qty * quant.lot_price
