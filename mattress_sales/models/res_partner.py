from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    customer_type_id = fields.Many2one(
        'customer.type', string='Customer Type', tracking=True
    )
    use_custom_discount = fields.Boolean(
        string='Special Discount',
        tracking=True,
        help='Tick to give this customer his own discount % instead of the '
             'discount of his Customer Type.',
    )
    custom_discount_percent = fields.Float(
        string='Special Discount %', digits=(5, 2), tracking=True
    )

    @api.constrains('custom_discount_percent')
    def _check_custom_discount_percent(self):
        for partner in self:
            if partner.custom_discount_percent < 0 or partner.custom_discount_percent > 100:
                raise ValidationError(_('Special Discount % must be between 0 and 100.'))

    @api.constrains('phone', 'customer_type_id')
    def _check_phone_for_customer_type(self):
        for partner in self:
            if partner.customer_type_id and not partner.phone:
                raise ValidationError(_(
                    'Mobile number is mandatory for a customer with a Customer Type.'
                ))

    def _get_mattress_discount(self):
        """Discount % of this customer: his special discount if set,
        else the discount of his Customer Type. None = nothing defined."""
        self.ensure_one()
        for partner in (self, self.commercial_partner_id):
            if partner.use_custom_discount:
                return partner.custom_discount_percent
        ctype = self.customer_type_id or self.commercial_partner_id.customer_type_id
        return ctype.discount_percent if ctype else None

    @api.model_create_multi
    def create(self, vals_list):
        # A customer created from a sale order / invoice (customer search mode):
        # Mobile and Customer Type are mandatory
        ctx = self.env.context
        if ctx.get('mattress_so_customer') or ctx.get('res_partner_search_mode') == 'customer':
            for vals in vals_list:
                if not vals.get('phone') or not vals.get('customer_type_id'):
                    raise ValidationError(_(
                        'Mobile number and Customer Type are mandatory '
                        'when creating a customer from a sale order or invoice.'
                    ))
        return super().create(vals_list)
