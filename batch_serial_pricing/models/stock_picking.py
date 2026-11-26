from odoo import api, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    batch_year = fields.Char('Batch / Year', copy=False,
                             help='Year or batch label for the serials received, e.g. 2024')
    show_batch_year = fields.Boolean(compute='_compute_show_batch_year')

    @api.depends('picking_type_code')
    def _compute_show_batch_year(self):
        for picking in self:
            picking.show_batch_year = picking.picking_type_code == 'incoming'

    def button_validate(self):
        for picking in self:
            if picking.picking_type_code == 'incoming' and not picking.batch_year \
                    and any(m.product_id.tracking == 'serial' for m in picking.move_ids):
                raise UserError('Please fill "Batch / Year" (for example 2024) before validating this receipt.')
        return super().button_validate()

    def _action_done(self):
        res = super()._action_done()
        for picking in self.filtered(lambda p: p.picking_type_code == 'incoming' and p.batch_year):
            picking._assign_batches()
        return res

    def _assign_batches(self):
        self.ensure_one()
        Batch = self.env['stock.batch']
        for ml in self.move_line_ids:
            lot = ml.lot_id
            product = ml.product_id
            if not lot or product.tracking != 'serial' or lot.batch_id:
                continue
            article = product.product_tmpl_id.article_id
            prefix = article.code if article else (product.default_code or product.name)
            name = '%s-%s' % (prefix, self.batch_year)
            batch = Batch.search([('name', '=', name), ('product_id', '=', product.id)], limit=1)
            if not batch:
                purchase_line = ml.move_id.purchase_line_id
                cost = purchase_line.price_unit if purchase_line else product.standard_price
                batch = Batch.create({
                    'name': name,
                    'product_id': product.id,
                    'year': self.batch_year,
                    'cost_price': cost,
                })
            lot.batch_id = batch
