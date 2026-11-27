from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    lot_price = fields.Float(
        string="MRP", digits="Product Price",
        help="MRP (selling price) of this lot. Used on sale orders and in the stock report.",
    )
    lot_cost = fields.Float(
        string="Cost Price", digits="Product Price",
        help="Purchase cost of this lot. Information only; accounting cost is governed by inventory valuation.",
    )
