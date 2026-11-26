from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockLot(models.Model):
    _inherit = 'stock.lot'

    batch_id = fields.Many2one('stock.batch', string='Batch', index=True,
                               domain="[('product_id', '=', product_id)]")
    article_id = fields.Many2one('stock.article', string='Article No.',
                                 related='product_id.product_tmpl_id.article_id', store=True, index=True)
    cost_price = fields.Float('Cost Price', related='batch_id.cost_price', store=True)
    selling_price = fields.Float('Selling Price', related='batch_id.selling_price', store=True)

    @api.constrains('batch_id', 'product_id')
    def _check_batch_product(self):
        for lot in self:
            if lot.batch_id and lot.batch_id.product_id != lot.product_id:
                raise ValidationError('Batch product and serial product must be the same.')
