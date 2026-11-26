from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    article_id = fields.Many2one('stock.article', string='Article No.', index=True)
