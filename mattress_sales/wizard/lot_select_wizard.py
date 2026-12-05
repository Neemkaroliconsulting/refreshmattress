from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleLotSelectWizard(models.TransientModel):
    _name = 'sale.lot.select.wizard'
    _description = 'Select Variant and Lot for Sale Order'

    order_id = fields.Many2one('sale.order')
    move_id = fields.Many2one('account.move')
    product_tmpl_id = fields.Many2one(
        'product.template',
        string='Product',
        required=True,
        domain=[('sale_ok', '=', True)],
    )
    selected_lot_id = fields.Many2one('stock.lot', string='Selected Lot')
    can_add = fields.Boolean(compute='_compute_can_add')
    line_ids = fields.One2many(
        'sale.lot.select.wizard.line', 'wizard_id', string='Variants / Lots'
    )

    @api.depends('order_id.state')
    def _compute_can_add(self):
        # Sale order: only a quotation can get new lines.
        # Confirmed (locked) order: popup is for viewing only.
        for wiz in self:
            wiz.can_add = not wiz.order_id or wiz.order_id.state in ('draft', 'sent')

    def _get_customer_type(self):
        """Customer type of the sale order or of the invoice."""
        self.ensure_one()
        if self.order_id:
            return self.order_id._get_customer_type()
        partner = self.move_id.partner_id
        return partner.customer_type_id or partner.commercial_partner_id.customer_type_id

    def _get_discount_percent(self):
        """Special discount of the customer, else his Customer Type discount."""
        self.ensure_one()
        partner = self.order_id.partner_id if self.order_id else self.move_id.partner_id
        discount = partner._get_mattress_discount() if partner else None
        return discount or 0.0

    @api.model
    def _get_variant_desc(self, product):
        values = product.product_template_variant_value_ids.mapped('name')
        return ', '.join(values) if values else product.display_name

    def _get_line_commands(self):
        """Commands to fill the popup: every variant of the product with its
        lots, location, available qty, age and MRP. Stock of all warehouses
        of the company is shown."""
        commands = [(5, 0, 0)]
        if not self.product_tmpl_id:
            return commands

        today = fields.Date.context_today(self)
        variants = self.product_tmpl_id.product_variant_ids
        company = self.order_id.company_id or self.move_id.company_id or self.env.company
        domain = [
            ('product_id', 'in', variants.ids),
            ('location_id.usage', '=', 'internal'),
            ('quantity', '>', 0),
            ('company_id', '=', company.id),
        ]
        quants = self.env['stock.quant'].search(domain, order='in_date, id')

        covered_variants = self.env['product.product']
        for quant in quants:
            available = quant.quantity - quant.reserved_quantity
            if available <= 0:
                continue
            covered_variants |= quant.product_id
            start = quant.in_date or quant.lot_id.create_date
            commands.append((0, 0, {
                'product_id': quant.product_id.id,
                'variant_desc': self._get_variant_desc(quant.product_id),
                'lot_id': quant.lot_id.id,
                'location_id': quant.location_id.id,
                'available_qty': available,
                'age_days': (today - start.date()).days if start else 0,
                'mrp': quant.lot_id.mrp or quant.product_id.lst_price,
                'is_selected': bool(self.selected_lot_id)
                               and quant.lot_id == self.selected_lot_id,
            }))

        # variants without stock are also shown, so the alternatives are visible
        for variant in variants - covered_variants:
            commands.append((0, 0, {
                'product_id': variant.id,
                'variant_desc': self._get_variant_desc(variant),
                'available_qty': 0.0,
                'mrp': variant.lst_price,
            }))
        return commands

    @api.onchange('product_tmpl_id')
    def _onchange_product_tmpl_id(self):
        self.line_ids = self._get_line_commands()

    def action_add_to_order(self):
        self.ensure_one()
        if self.order_id and self.order_id.state not in ('draft', 'sent'):
            raise UserError(_('Lines can not be added to a confirmed sales order.'))
        lines_to_add = self.line_ids.filtered(lambda l: l.qty_to_sell > 0)
        if not lines_to_add:
            raise UserError(_('Please enter Qty to Sell on at least one line.'))

        # Qty of a lot can not be more than the qty available in that lot
        for line in lines_to_add:
            if line.qty_to_sell > line.available_qty + 0.0001:
                raise UserError(_(
                    'Lot %(lot)s has only %(avail)s qty available, '
                    'but you entered %(qty)s.',
                    lot=line.lot_id.display_name or line.variant_desc,
                    avail=line.available_qty,
                    qty=line.qty_to_sell,
                ))

        if self.order_id:
            # One order is delivered from one warehouse: the order takes the
            # warehouse of the chosen lots.
            warehouses = lines_to_add.mapped('location_id.warehouse_id')
            if len(warehouses) > 1:
                raise UserError(_(
                    'The selected lots are in different warehouses (%s). '
                    'Please make a separate order for each warehouse.',
                    ', '.join(warehouses.mapped('name')),
                ))
            if warehouses and warehouses != self.order_id.warehouse_id:
                self.order_id.warehouse_id = warehouses

        vals_list = []
        for line in lines_to_add:
            if self.move_id:
                vals_list.append((0, 0, {
                    'product_id': line.product_id.id,
                    'quantity': line.qty_to_sell,
                    'price_unit': line.mrp,
                    'discount': line.discount,
                    'lot_id': line.lot_id.id,
                }))
            else:
                vals_list.append({
                    'order_id': self.order_id.id,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.qty_to_sell,
                    'price_unit': line.mrp,
                    'discount': line.discount,
                    'lot_id': line.lot_id.id,
                })
        if self.move_id:
            # customer invoice: add the invoice lines
            self.move_id.write({'invoice_line_ids': vals_list})
        else:
            self.env['sale.order.line'].create(vals_list)
            # add free items of running schemes, if any
            self.order_id._apply_schemes()
        return {'type': 'ir.actions.act_window_close'}


class SaleLotSelectWizardLine(models.TransientModel):
    _name = 'sale.lot.select.wizard.line'
    _description = 'Select Variant and Lot Line'

    wizard_id = fields.Many2one(
        'sale.lot.select.wizard', required=True, ondelete='cascade'
    )
    product_id = fields.Many2one('product.product', string='Variant')
    variant_desc = fields.Char(string='Colour / Size')
    lot_id = fields.Many2one('stock.lot', string='Lot')
    location_id = fields.Many2one('stock.location', string='Location')
    available_qty = fields.Float(string='Available')
    age_days = fields.Integer(string='Age (Days)')
    mrp = fields.Float(string='MRP', digits='Product Price')
    is_selected = fields.Boolean(string='Selected on Line')
    discount = fields.Float(string='Discount %', compute='_compute_net_price')
    net_price = fields.Float(
        string='Net Price', compute='_compute_net_price', digits='Product Price'
    )
    qty_to_sell = fields.Float(string='Qty to Sell')

    @api.depends(
        'mrp',
        'wizard_id.order_id.partner_id.customer_type_id',
        'wizard_id.order_id.partner_id.customer_type_id.discount_percent',
        'wizard_id.order_id.partner_id.use_custom_discount',
        'wizard_id.order_id.partner_id.custom_discount_percent',
        'wizard_id.move_id.partner_id.customer_type_id',
        'wizard_id.move_id.partner_id.customer_type_id.discount_percent',
        'wizard_id.move_id.partner_id.use_custom_discount',
        'wizard_id.move_id.partner_id.custom_discount_percent',
    )
    def _compute_net_price(self):
        for line in self:
            wizard = line.wizard_id
            discount = wizard._get_discount_percent() if wizard else 0.0
            line.discount = discount
            line.net_price = line.mrp * (1 - discount / 100.0)

    @api.onchange('qty_to_sell')
    def _onchange_qty_to_sell(self):
        for line in self:
            if line.qty_to_sell > line.available_qty + 0.0001:
                qty = line.qty_to_sell
                line.qty_to_sell = line.available_qty
                return {'warning': {
                    'title': _('Not enough qty in lot'),
                    'message': _(
                        'Lot %(lot)s has only %(avail)s qty available. '
                        'You entered %(qty)s.',
                        lot=line.lot_id.display_name or line.variant_desc,
                        avail=line.available_qty,
                        qty=qty,
                    ),
                }}
