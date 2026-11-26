from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    batch_id = fields.Many2one('stock.batch', string='Batch',
                               domain="[('product_id', '=', product_id)]")

    @api.onchange('product_id')
    def _onchange_product_clear_batch(self):
        for line in self:
            if line.batch_id and line.batch_id.product_id != line.product_id:
                line.batch_id = False
