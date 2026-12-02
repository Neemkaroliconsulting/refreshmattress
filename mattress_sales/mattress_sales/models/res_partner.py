from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    customer_type_id = fields.Many2one(
        'customer.type', string='Customer Type', tracking=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        # Customer created from the sale order form: Mobile and Customer Type are mandatory
        if self.env.context.get('mattress_so_customer'):
            for vals in vals_list:
                if not vals.get('mobile') or not vals.get('customer_type_id'):
                    raise ValidationError(_(
                        'Mobile number and Customer Type are mandatory '
                        'when creating a customer from a sale order.'
                    ))
        return super().create(vals_list)
