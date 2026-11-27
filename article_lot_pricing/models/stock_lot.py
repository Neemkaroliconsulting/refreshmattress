from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    lot_price = fields.Float(
        string="Lot Price", digits="Product Price",
        help="Selling price (MRP) of this lot. Used on sale orders and in the lot-wise stock report.",
    )
