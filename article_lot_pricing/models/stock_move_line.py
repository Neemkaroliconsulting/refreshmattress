from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    lot_price = fields.Float(
        string="Lot Price", digits="Product Price", copy=False,
        help="Price of the lot. Saved on the lot when the receipt is validated.",
    )

    @api.onchange("lot_id")
    def _onchange_lot_id_lot_price(self):
        for line in self:
            if line.lot_id and line.lot_id.lot_price:
                line.lot_price = line.lot_id.lot_price

    def _prepare_new_lot_vals(self):
        vals = super()._prepare_new_lot_vals()
        if self.lot_price:
            vals["lot_price"] = self.lot_price
        return vals

    def _action_done(self):
        res = super()._action_done()
        # Existing lot without a price: take the price typed on the receipt line.
        for line in self:
            if not line.exists():
                continue
            if (line.lot_id and line.lot_price and not line.lot_id.lot_price
                    and line.picking_id.picking_type_code == "incoming"):
                line.lot_id.lot_price = line.lot_price
        return res
