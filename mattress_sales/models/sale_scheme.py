from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SaleScheme(models.Model):
    _name = 'sale.scheme'
    _description = 'Sales Scheme (Buy X Get Y Free)'
    _order = 'sequence, id'

    name = fields.Char(string='Scheme Name', required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    date_from = fields.Date(string='Valid From')
    date_to = fields.Date(string='Valid To')
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company
    )

    # who gets the scheme (empty = everyone)
    customer_type_ids = fields.Many2many(
        'customer.type',
        'sale_scheme_customer_type_rel', 'scheme_id', 'customer_type_id',
        string='Customer Types',
        help='Scheme applies to customers of these types, OR to the specific customers / dealers below. Leave all empty for everyone.',
    )
    partner_ids = fields.Many2many(
        'res.partner',
        'sale_scheme_partner_rel', 'scheme_id', 'partner_id',
        string='Specific Customers',
        help='Scheme applies to these customers, OR to the customer types / dealers. Leave all empty for everyone.',
    )
    dealer_ids = fields.Many2many(
        'res.partner',
        'sale_scheme_dealer_rel', 'scheme_id', 'partner_id',
        string='Specific Dealers',
        domain="[('customer_type_id', '=', %s)]" % 0,  # real domain is set in the view
        help='Only customers whose Customer Type is Dealer are listed. '
             'Scheme applies to these dealers, OR to the customer types / customers. Leave all empty for everyone.',
    )

    # what has to be bought
    buy_template_ids = fields.Many2many(
        'product.template',
        'sale_scheme_buy_template_rel', 'scheme_id', 'template_id',
        string='Buy: Products',
    )
    buy_qty = fields.Float(string='Buy Qty (Min)', default=10.0, required=True)

    # what is given free
    free_product_id = fields.Many2one(
        'product.product', string='Free Product', required=True
    )
    free_qty = fields.Float(string='Free Qty', default=1.0, required=True)
    repeat = fields.Boolean(
        string='Repeat',
        default=True,
        help='If ticked, the free qty is given for every multiple of Buy Qty '
             '(e.g. buy 20 = 4 free when the scheme is buy 10 get 2).',
    )

    @api.constrains('buy_qty', 'free_qty', 'buy_template_ids')
    def _check_scheme(self):
        for rec in self:
            if rec.buy_qty <= 0 or rec.free_qty <= 0:
                raise ValidationError(_('Buy Qty and Free Qty must be greater than zero.'))
            if not rec.buy_template_ids:
                raise ValidationError(_('Select at least one Product to buy.'))

    @api.constrains('dealer_ids')
    def _check_dealers(self):
        dealer_type = self.env.ref('mattress_sales.customer_type_dealer', raise_if_not_found=False)
        for rec in self:
            if not dealer_type:
                continue
            for dealer in rec.dealer_ids:
                dtype = dealer.customer_type_id or dealer.commercial_partner_id.customer_type_id
                if dtype != dealer_type:
                    raise ValidationError(_(
                        '%s is not a Dealer. Only customers with Customer Type "Dealer" '
                        'can be selected in Specific Dealers.', dealer.display_name
                    ))

    def _is_applicable(self, order):
        self.ensure_one()
        order_date = (order.date_order or fields.Datetime.now()).date()
        if self.date_from and order_date < self.date_from:
            return False
        if self.date_to and order_date > self.date_to:
            return False
        if self.company_id and self.company_id != order.company_id:
            return False
        # Customer Types, Specific Customers and Specific Dealers work as OR:
        # the scheme applies if the customer matches any one of them.
        # All empty = everyone.
        if self.customer_type_ids or self.partner_ids or self.dealer_ids:
            partner = order.partner_id
            commercial = partner.commercial_partner_id
            type_ok = bool(self.customer_type_ids) and \
                order._get_customer_type() in self.customer_type_ids
            partner_ok = bool(self.partner_ids) and (
                partner in self.partner_ids or commercial in self.partner_ids
            )
            dealer_ok = bool(self.dealer_ids) and (
                partner in self.dealer_ids or commercial in self.dealer_ids
            )
            if not (type_ok or partner_ok or dealer_ok):
                return False
        return True

    def _line_matches(self, line):
        self.ensure_one()
        product = line.product_id
        if not product:
            return False
        return product.product_tmpl_id in self.buy_template_ids
