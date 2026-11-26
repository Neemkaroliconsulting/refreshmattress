from odoo import models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        for picking in self.filtered(lambda p: p.picking_type_code == "incoming"):
            for move in picking.move_ids:
                new_serials = move.move_line_ids.filtered(lambda l: l.lot_name and not l.lot_id)
                if move.mattress_article_id and new_serials and not move.mattress_batch_id:
                    raise UserError(_(
                        "Select a Batch on the line for %(product)s before validating "
                        "(article %(article)s).",
                        product=move.product_id.display_name,
                        article=move.mattress_article_id.article_code,
                    ))
        return super().button_validate()
