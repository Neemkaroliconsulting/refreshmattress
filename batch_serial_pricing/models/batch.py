from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockBatch(models.Model):
    _name = 'stock.batch'
    _description = 'Batch (Lot)'
    _order = 'article_id, product_id, year, id'

    name = fields.Char('Batch No.', required=True, index=True, help='e.g. 5343-2024')
    article_id = fields.Many2one('stock.article', string='Article',
                                 related='product_id.product_tmpl_id.article_id', store=True, index=True)
    product_id = fields.Many2one('product.product', string='Product', required=True,
                                 domain="[('tracking', '=', 'serial')]")
    year = fields.Char('Year')
    purchase_date = fields.Date('Purchase Date', default=fields.Date.context_today)
    cost_price = fields.Float('Cost Price', digits='Product Price')
    lot_ids = fields.One2many('stock.lot', 'batch_id', string='Serial Numbers')
    purchased_qty = fields.Integer('Purchased Qty', compute='_compute_qty')
    available_qty = fields.Float('Available Qty', compute='_compute_qty')
    sold_qty = fields.Integer('Sold Qty (Delivered)', compute='_compute_qty')
    stock_cost_value = fields.Float('Stock Cost Value', compute='_compute_qty')
    sold_amount = fields.Float('Sold Amount', compute='_compute_qty')
    avg_sold_price = fields.Float('Avg Sold Price', compute='_compute_qty')
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)

    _name_product_uniq = models.Constraint(
        'unique(name, product_id)', 'This batch already exists for the product!')

    @api.depends('lot_ids')
    def _compute_qty(self):
        MoveLine = self.env['stock.move.line']
        SaleLine = self.env['sale.order.line']
        for rec in self:
            lots = rec.lot_ids
            avail = sum(lots.mapped('product_qty'))
            rec.purchased_qty = len(lots)
            rec.available_qty = avail
            rec.stock_cost_value = avail * rec.cost_price
            sold_lots = rec.env['stock.lot']
            if lots:
                sold_lines = MoveLine.search([
                    ('lot_id', 'in', lots.ids),
                    ('state', '=', 'done'),
                    ('location_dest_id.usage', '=', 'customer'),
                ])
                sold_lots = sold_lines.lot_id.filtered(lambda l: l.product_qty <= 0)
            rec.sold_qty = len(sold_lots)
            rec_id = rec._origin.id
            qty = amount = 0.0
            if rec_id:
                lines = SaleLine.search([
                    ('batch_id', '=', rec_id),
                    ('state', 'in', ('sale', 'done')),
                ])
                qty = sum(lines.mapped('product_uom_qty'))
                amount = sum(lines.mapped('price_subtotal'))
            rec.sold_amount = amount
            rec.avg_sold_price = amount / qty if qty else 0.0

    @api.depends('name', 'lot_ids')
    def _compute_display_name(self):
        show = self.env.context.get('show_available')
        for rec in self:
            if show:
                avail = int(sum(rec.lot_ids.mapped('product_qty')))
                rec.display_name = '%s (%s bacha)' % (rec.name, avail)
            else:
                rec.display_name = rec.name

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

    @api.constrains('cost_price')
    def _check_prices(self):
        for rec in self:
            if rec.cost_price < 0:
                raise ValidationError('Cost price cannot be negative.')
