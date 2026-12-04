import logging

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    mattress_picking_id = fields.Many2one(
        'stock.picking', string='Delivery', copy=False, readonly=True
    )

    def _mattress_amount_to_pay(self):
        """Odoo 20 keeps payments that are not yet matched with a bank
        statement outside amount_residual, so they are subtracted here."""
        self.ensure_one()
        unmatched = self.reconciled_payment_ids.filtered(
            lambda p: not p.is_reconciled and not p.is_matched and p.state == 'paid'
        )
        paid = sum(
            p.currency_id._convert(p.amount, self.currency_id, self.company_id, p.date)
            for p in unmatched
        )
        return max(self.amount_residual - paid, 0.0)

    def action_view_mattress_delivery(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Delivery'),
            'res_model': 'stock.picking',
            'res_id': self.mattress_picking_id.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
        }

    def action_open_lot_wizard(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(_('Please select a customer first.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Select Variant / Lot'),
            'res_model': 'sale.lot.select.wizard',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
            'context': {'default_move_id': self.id},
        }

    # ------------------------------------------------------------------
    # Confirm button on a customer invoice:
    #   post invoice -> validate delivery (stock goes out) -> open Pay popup
    # The form's Confirm button calls action_post with the context
    # disable_abnormal_invoice_detection=False (automatic posting never does).
    # ------------------------------------------------------------------
    def action_post(self):
        # only a single draft invoice is handled by this flow
        was_draft = len(self) == 1 and self.state == 'draft'
        res = super().action_post()
        confirm_button = not self.env.context.get('disable_abnormal_invoice_detection', True)
        _logger.info(
            'mattress confirm flow: moves=%s was_draft=%s confirm_button=%s state=%s type=%s',
            self.ids, was_draft, confirm_button, self.mapped('state'), self.mapped('move_type'),
        )
        if not (was_draft and confirm_button):
            return res
        invoice = self.filtered(lambda m: m.move_type == 'out_invoice' and m.state == 'posted')
        if not invoice:
            return res
        invoice._mattress_deliver()
        if invoice._mattress_amount_to_pay() > 0:
            return invoice.action_open_split_payment()
        return res

    # ------------------------------------------------------------------
    # Split payment popup (Cash + UPI + Bank/Card ... in one go)
    # ------------------------------------------------------------------
    def action_open_split_payment(self):
        self.ensure_one()
        if self._mattress_amount_to_pay() <= 0:
            raise UserError(_('Nothing left to pay on this invoice.'))
        wizard = self.env['mattress.payment.wizard'].create({'move_id': self.id})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Register Payment'),
            'res_model': 'mattress.payment.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }

    def action_register_payment(self):
        # the Pay button of a customer invoice opens the split payment popup
        if (len(self) == 1 and self.move_type == 'out_invoice'
                and self.state == 'posted' and self._mattress_amount_to_pay() > 0):
            return self.action_open_split_payment()
        return super().action_register_payment()

    def _mattress_lot_location(self, line):
        """Internal location where the lot of an invoice line is in stock."""
        self.ensure_one()
        quant = self.env['stock.quant'].search([
            ('lot_id', '=', line.lot_id.id),
            ('product_id', '=', line.product_id.id),
            ('location_id.usage', '=', 'internal'),
            ('quantity', '>', 0),
            ('company_id', '=', self.company_id.id),
        ], order='in_date, id', limit=1)
        return quant.location_id

    def _mattress_deliver(self):
        """Create and validate the delivery of a manually made invoice,
        with the lot chosen on each invoice line. Lines that come from a
        sale order are skipped: their delivery is handled by the order.

        The delivery goes out of the warehouse where the chosen lots are.
        Billing without stock is allowed: a lot/serial tracked product
        without a lot on the line is only billed (no stock move), because
        Odoo cannot deliver a tracked product without a lot."""
        self.ensure_one()
        if self.mattress_picking_id:
            return self.mattress_picking_id
        product_lines = self.invoice_line_ids.filtered(
            lambda l: l.display_type == 'product'
            and l.product_id.is_storable
            and l.quantity > 0
            and not l.sale_line_ids
        )
        # tracked product without a lot: bill only, no delivery
        skipped = product_lines.filtered(
            lambda l: l.product_id.tracking != 'none' and not l.lot_id
        )
        lines = product_lines - skipped
        if skipped:
            self.message_post(body=_(
                'Billed without delivery (no lot selected): %s',
                ', '.join(skipped.mapped('product_id.display_name')),
            ))
        if not lines:
            details = ', '.join(
                '%s [storable=%s, qty=%s, from_sale_order=%s]' % (
                    l.product_id.display_name, l.product_id.is_storable,
                    l.quantity, bool(l.sale_line_ids),
                )
                for l in self.invoice_line_ids.filtered(lambda l: l.display_type == 'product')
            )
            _logger.info('mattress delivery skipped for %s: %s', self.name, details)
            self.message_post(body=_('No delivery created. Invoice lines: %s', details))
            return False

        # warehouse of the chosen lots (one invoice = one warehouse)
        lot_locations = {
            line.id: self._mattress_lot_location(line)
            for line in lines if line.lot_id
        }
        warehouses = self.env['stock.warehouse']
        for location in lot_locations.values():
            warehouses |= location.warehouse_id
        if len(warehouses) > 1:
            raise UserError(_(
                'The lots on this invoice are in different warehouses (%s). '
                'Please make a separate invoice for each warehouse.',
                ', '.join(warehouses.mapped('name')),
            ))
        warehouse = warehouses or self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1
        )
        picking_type = warehouse.out_type_id
        if not picking_type:
            raise UserError(_('No delivery operation type found for this company.'))
        src = picking_type.default_location_src_id
        dest = self.partner_id.property_stock_customer

        # the invoice form context has default_move_type='out_invoice' etc.
        # which must not leak into the stock records
        ctx = {
            k: v for k, v in self.env.context.items()
            if not k.startswith(('default_', 'search_default_'))
        }
        Picking = self.env['stock.picking'].with_context(ctx)
        Move = self.env['stock.move'].with_context(ctx)
        MoveLine = self.env['stock.move.line'].with_context(ctx)

        picking = Picking.create({
            'partner_id': self.partner_id.id,
            'picking_type_id': picking_type.id,
            'location_id': src.id,
            'location_dest_id': dest.id,
            'origin': self.name,
        })
        pairs = []
        for line in lines:
            move = Move.create({
                'picking_id': picking.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'uom_id': line.product_uom_id.id,
                'location_id': src.id,
                'location_dest_id': dest.id,
            })
            pairs.append((line, move))
        picking.action_confirm()

        for line, move in pairs:
            if line.lot_id:
                # same lot (and the location it is in) as on the invoice line
                lot_location = lot_locations.get(line.id) or src
                MoveLine.create({
                    'move_id': move.id,
                    'picking_id': picking.id,
                    'product_id': line.product_id.id,
                    'uom_id': line.product_uom_id.id,
                    'lot_id': line.lot_id.id,
                    'quantity': line.quantity,
                    'location_id': lot_location.id,
                    'location_dest_id': dest.id,
                })
            else:
                move._action_assign()
                if move.quantity < move.product_uom_qty:
                    move.quantity = move.product_uom_qty
        picking.move_ids.write({'picked': True})

        picking.with_context(skip_backorder=True).button_validate()
        if picking.state != 'done':
            raise UserError(_(
                'The delivery %s could not be validated automatically. '
                'Please check the stock and the lots on the invoice lines.',
                picking.name,
            ))
        self.mattress_picking_id = picking
        self.message_post(body=_('Delivery %s validated.', picking.name))
        return picking
