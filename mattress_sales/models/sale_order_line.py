from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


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
            and not l.qty_invoiced
        )
        for line in lot_lines:
            line.price_unit = line.lot_id.mrp
        super(SaleOrderLine, self - lot_lines)._compute_price_unit()

    @api.depends(
        'order_id.partner_id',
        'order_id.partner_id.customer_type_id',
        'order_id.partner_id.customer_type_id.discount_percent',
        'order_id.partner_id.use_custom_discount',
        'order_id.partner_id.custom_discount_percent',
        'is_scheme_free',
    )
    def _compute_discount(self):
        # Customer discount: special discount of the customer if set,
        # else the discount of his Customer Type (Dealer / Customer / Relative / VIP ...).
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
            partner = line.order_id.partner_id
            discount = partner._get_mattress_discount() if partner else None
            if discount is not None:
                line.discount = discount

    # ------------------------------------------------------------------
    # Lot qty mapping: sell qty can not be more than the qty of the lot
    # ------------------------------------------------------------------
    def _get_lot_available_qty(self):
        """Free qty of the selected lot (in the warehouse of the order)."""
        self.ensure_one()
        order = self.order_id
        domain = [
            ('lot_id', '=', self.lot_id.id),
            ('product_id', '=', self.product_id.id),
            ('location_id.usage', '=', 'internal'),
        ]
        warehouse = order.warehouse_id
        if warehouse:
            domain.append(('location_id', 'child_of', warehouse.view_location_id.id))
        quants = self.env['stock.quant'].sudo().search(domain)
        return sum(quants.mapped('quantity')) - sum(quants.mapped('reserved_quantity'))

    def _get_lot_qty_problem(self):
        """Returns an error text when the qty is more than the lot qty, else False."""
        self.ensure_one()
        if self.display_type or not self.lot_id or not self.product_id:
            return False
        if self.order_id.state not in ('draft', 'sent'):
            return False
        available = self._get_lot_available_qty()
        # same lot can be on more than one line of this order
        other_qty = sum(
            l.product_uom_qty
            for l in self.order_id.order_line
            if l != self and not l.display_type and l.lot_id == self.lot_id
        )
        if self.product_uom_qty + other_qty > available + 0.0001:
            return _(
                'Lot %(lot)s has only %(avail)s qty available (product: %(product)s). '
                'You entered %(qty)s qty (including other lines of this order).',
                lot=self.lot_id.display_name,
                avail=available,
                product=self.product_id.display_name,
                qty=self.product_uom_qty + other_qty,
            )
        return False

    @api.constrains('lot_id', 'product_uom_qty', 'product_id')
    def _check_qty_vs_lot(self):
        for line in self:
            problem = line._get_lot_qty_problem()
            if problem:
                raise ValidationError(problem)

    @api.onchange('lot_id', 'product_uom_qty')
    def _onchange_qty_vs_lot(self):
        for line in self:
            problem = line._get_lot_qty_problem()
            if problem:
                return {'warning': {'title': _('Not enough qty in lot'), 'message': problem}}

    # ------------------------------------------------------------------
    # View button: opens the Variant / Lot popup of this line's product
    # ------------------------------------------------------------------
    def action_view_lot(self):
        """View button on the order line: opens the Select Variant / Lot popup.
        Quotation: 'Add to Order' button is visible.
        Confirmed sales order: popup is only for viewing (no Add to Order)."""
        self.ensure_one()
        if not self.product_id:
            raise UserError(_('Please select a product on this line.'))
        wizard = self.env['sale.lot.select.wizard'].create({
            'order_id': self.order_id.id,
            'product_tmpl_id': self.product_id.product_tmpl_id.id,
            'selected_lot_id': self.lot_id.id,
        })
        wizard.line_ids = wizard._get_line_commands()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Select Variant / Lot'),
            'res_model': 'sale.lot.select.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }
