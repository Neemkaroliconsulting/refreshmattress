from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    lot_price = fields.Float(
        string="MRP", digits="Product Price", copy=False,
        help="MRP of the lot. Saved on the lot when the receipt is validated.",
    )
    lot_cost = fields.Float(
        string="Cost Price", digits="Product Price", copy=False,
        help="Cost of the lot. Saved on the lot when the receipt is validated.",
    )

    @api.onchange("lot_id")
    def _onchange_lot_id_lot_price(self):
        for line in self:
            if line.lot_id:
                if line.lot_id.lot_price:
                    line.lot_price = line.lot_id.lot_price
                if line.lot_id.lot_cost:
                    line.lot_cost = line.lot_id.lot_cost

    def _prepare_new_lot_vals(self):
        vals = super()._prepare_new_lot_vals()
        if self.lot_price:
            vals["lot_price"] = self.lot_price
        if self.lot_cost:
            vals["lot_cost"] = self.lot_cost
        return vals

    def _action_done(self):
        res = super()._action_done()
        # Existing lot without MRP/cost: take the values typed on the receipt line.
        for line in self:
            if not line.exists() or not line.lot_id:
                continue
            if line.picking_id.picking_type_code != "incoming":
                continue
            if line.lot_price and not line.lot_id.lot_price:
                line.lot_id.lot_price = line.lot_price
            if line.lot_cost and not line.lot_id.lot_cost:
                line.lot_id.lot_cost = line.lot_cost
        return res
