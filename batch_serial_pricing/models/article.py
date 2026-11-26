from odoo import api, fields, models


class StockArticle(models.Model):
    _name = 'stock.article'
    _description = 'Article'
    _rec_name = 'code'

    code = fields.Char('Article No.', required=True, index=True)
    description = fields.Char('Description')
    product_tmpl_ids = fields.One2many('product.template', 'article_id', string='Products')
    batch_ids = fields.One2many('stock.batch', 'article_id', string='Batches')
    product_count = fields.Integer(compute='_compute_counts')
    batch_count = fields.Integer(compute='_compute_counts')

    _code_uniq = models.Constraint('unique(code)', 'Article No. must be unique!')

    @api.depends('product_tmpl_ids', 'batch_ids')
    def _compute_counts(self):
        for rec in self:
            rec.product_count = len(rec.product_tmpl_ids)
            rec.batch_count = len(rec.batch_ids)

    def action_view_batches(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('batch_serial_pricing.action_stock_batch')
        action['domain'] = [('article_id', '=', self.id)]
        action['context'] = {'default_article_id': self.id}
        return action
