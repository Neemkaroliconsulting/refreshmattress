from odoo import models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    def _prepare_new_lot_vals(self):
        vals = super()._prepare_new_lot_vals()
        batch = self.move_id.mattress_batch_id
        if batch:
            vals["mattress_batch_id"] = batch.id
        return vals
