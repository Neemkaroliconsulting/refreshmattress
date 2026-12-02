from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    lot_id = fields.Many2one(
        'stock.lot',
        string='Lot',
        domain="[('product_id', '=', product_id)]",
        copy=False,
    )
    scheme_id = fields.Many2one('sale.scheme', string='Scheme', copy=False, readonly=True)
    is_scheme_free = fields.Boolean(string='Free (Scheme)', copy=False, readonly=True)

    @api.depends('lot_id')
    def _compute_price_unit(self):
        # Lot wise MRP: price comes from the selected lot
        lot_lines = self.filtered(
            lambda l: l.lot_id and l.lot_id.mrp
            and not l.qty_invoiced and not l.is_scheme_free
        )
        for line in lot_lines:
            line.price_unit = line.lot_id.mrp
        super(SaleOrderLine, self - lot_lines)._compute_price_unit()

    @api.depends('order_id.partner_id', 'order_id.partner_id.customer_type_id', 'is_scheme_free')
    def _compute_discount(self):
        # Customer type discount (Dealer / Customer / Relative / VIP ...).
        # Confirmed orders are left untouched.
        locked = self.filtered(lambda l: l.order_id.state not in ('draft', 'sent'))
        open_lines = self - locked
        super(SaleOrderLine, open_lines)._compute_discount()
        for line in open_lines:
            if line.display_type:
                continue
            if line.is_scheme_free:
                line.discount = 100.0
                continue
            ctype = line.order_id._get_customer_type() if line.order_id else False
            if ctype:
                line.discount = ctype.discount_percent
