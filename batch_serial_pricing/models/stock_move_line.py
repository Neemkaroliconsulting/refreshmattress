from odoo import api, models
from odoo.exceptions import ValidationError


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    @api.constrains('lot_id')
    def _check_serial_matches_sale_batch(self):
        """If the sale line chose a batch, only serials of that batch may be delivered."""
        for ml in self:
            sale_line = ml.move_id.sale_line_id
            if sale_line and sale_line.batch_id and ml.lot_id \
                    and ml.location_dest_id.usage == 'customer' \
                    and ml.lot_id.batch_id != sale_line.batch_id:
                raise ValidationError(
                    "Sale order selected batch '%s', but serial '%s' belongs to batch '%s'." % (
                        sale_line.batch_id.name, ml.lot_id.name,
                        ml.lot_id.batch_id.name or 'None'))
