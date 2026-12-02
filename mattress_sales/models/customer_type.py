from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CustomerType(models.Model):
    _name = 'customer.type'
    _description = 'Customer Type'
    _order = 'name'

    name = fields.Char(string='Customer Type', required=True)
    discount_percent = fields.Float(string='Discount %', digits=(5, 2))
    active = fields.Boolean(default=True)

    @api.constrains('discount_percent')
    def _check_discount_percent(self):
        for rec in self:
            if rec.discount_percent < 0 or rec.discount_percent > 100:
                raise ValidationError(_('Discount % must be between 0 and 100.'))
