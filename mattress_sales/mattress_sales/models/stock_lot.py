from odoo import fields, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    mrp = fields.Float(string='MRP', digits='Product Price')
    age_days = fields.Integer(string='Age (Days)', compute='_compute_age_days')

    def _compute_age_days(self):
        today = fields.Date.context_today(self)
        for lot in self:
            if lot.create_date:
                lot.age_days = (today - lot.create_date.date()).days
            else:
                lot.age_days = 0
