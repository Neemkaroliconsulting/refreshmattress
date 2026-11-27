from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    sale_lot_id = fields.Many2one(
        "stock.lot", string="Sale Lot", related="sale_line_id.lot_id", readonly=True,
    )

    def _update_reserved_quantity(self, need, location_id, *args, **kwargs):
        # If the sale order line names a lot, reserve that lot (not whichever Odoo picks first).
        lot = self.sale_lot_id
        if lot and not args and not kwargs.get("lot_id"):
            kwargs["lot_id"] = lot
        return super()._update_reserved_quantity(need, location_id, *args, **kwargs)
