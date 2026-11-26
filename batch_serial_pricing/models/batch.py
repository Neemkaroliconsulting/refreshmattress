from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockBatch(models.Model):
    _name = 'stock.batch'
    _description = 'Batch (Lot) with price'
    _order = 'article_id, product_id, year, id'

    name = fields.Char('Batch No.', required=True, index=True, help='e.g. 5343-2024')
    article_id = fields.Many2one('stock.article', string='Article',
                                 related='product_id.product_tmpl_id.article_id', store=True, index=True)
    product_id = fields.Many2one('product.product', string='Product', required=True,
                                 domain="[('tracking', '=', 'serial')]")
    year = fields.Char('Year')
    purchase_date = fields.Date('Purchase Date', default=fields.Date.context_today)
    cost_price = fields.Float('Cost Price', required=True, digits='Product Price')
    selling_price = fields.Float('Selling Price / MRP', required=True, digits='Product Price')
    lot_ids = fields.One2many('stock.lot', 'batch_id', string='Serial Numbers')
    purchased_qty = fields.Integer('Purchased Qty', compute='_compute_qty')
    available_qty = fields.Float('Available Qty', compute='_compute_qty')
    sold_qty = fields.Integer('Sold Qty', compute='_compute_qty')
    stock_cost_value = fields.Float('Stock Cost Value', compute='_compute_qty')
    stock_sale_value = fields.Float('Stock Selling Value', compute='_compute_qty')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)

    _name_product_uniq = models.Constraint(
        'unique(name, product_id)', 'This batch already exists for the product!')

    @api.depends('lot_ids')
    def _compute_qty(self):
        MoveLine = self.env['stock.move.line']
        for rec in self:
            lots = rec.lot_ids
            avail = sum(lots.mapped('product_qty'))
            sold_lines = MoveLine.search([
                ('lot_id', 'in', lots.ids),
                ('state', '=', 'done'),
                ('location_dest_id.usage', '=', 'customer'),
            ])
            # a serial returned and in stock again is not counted as sold
            sold_lots = sold_lines.lot_id.filtered(lambda l: l.product_qty <= 0)
            rec.purchased_qty = len(lots)
            rec.available_qty = avail
            rec.sold_qty = len(sold_lots)
            rec.stock_cost_value = avail * rec.cost_price
            rec.stock_sale_value = avail * rec.selling_price

    def action_view_serials(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Serial Numbers',
            'res_model': 'stock.lot',
            'view_mode': 'list,form',
            'domain': [('batch_id', '=', self.id)],
            'context': {'default_batch_id': self.id, 'default_product_id': self.product_id.id},
        }

    @api.constrains('cost_price', 'selling_price')
    def _check_prices(self):
        for rec in self:
            if rec.cost_price < 0 or rec.selling_price < 0:
                raise ValidationError('Prices cannot be negative.')
