from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    batch_id = fields.Many2one('stock.batch', string='Batch',
                               domain="[('product_id', '=', product_id)]")

    @api.depends('batch_id')
    def _compute_price_unit(self):
        super()._compute_price_unit()
        for line in self:
            if line.batch_id and not line.qty_invoiced:
                line.price_unit = line.batch_id.selling_price

    @api.onchange('batch_id')
    def _onchange_batch_id(self):
        for line in self:
            if line.batch_id:
                line.price_unit = line.batch_id.selling_price
