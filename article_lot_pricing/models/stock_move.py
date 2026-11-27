from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    sale_lot_id = fields.Many2one(
        "stock.lot", string="Sale Lot", related="sale_line_id.lot_id", readonly=True,
    )

    def _get_po_lot_cost(self):
        """Unit cost of this receipt line as per its purchase order line (0 if not from a PO)."""
        self.ensure_one()
        pol = self.purchase_line_id
        if not pol:
            return 0.0
        if hasattr(pol, "_get_stock_move_price_unit"):
            try:
                return pol._get_stock_move_price_unit()
            except (AttributeError, TypeError, ValueError):
                pass
        return pol.price_unit * (1 - (pol.discount or 0.0) / 100.0)

    def _update_reserved_quantity(self, need, location_id, *args, **kwargs):
        # If the sale order line names a lot, reserve that lot (not whichever Odoo picks first).
        lot = self.sale_lot_id
        if lot and not args and not kwargs.get("lot_id"):
            kwargs["lot_id"] = lot
        return super()._update_reserved_quantity(need, location_id, *args, **kwargs)
