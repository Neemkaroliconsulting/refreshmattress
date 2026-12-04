import logging

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_customer_type(self):
        self.ensure_one()
        partner = self.partner_id
        return partner.customer_type_id or partner.commercial_partner_id.customer_type_id

    # ------------------------------------------------------------------
    # Variant / Lot popup
    # ------------------------------------------------------------------
    def action_open_lot_wizard(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(_('Please select a customer first.'))
        action = {
            'type': 'ir.actions.act_window',
            'name': _('Select Variant / Lot'),
            'res_model': 'sale.lot.select.wizard',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }
        template_id = self.env.context.get('default_product_tmpl_id')
        if template_id:
            # opened from the product selection on the order line:
            # the product is already known, so fill the popup right away
            wizard = self.env['sale.lot.select.wizard'].create({
                'order_id': self.id,
                'product_tmpl_id': template_id,
            })
            wizard.line_ids = wizard._get_line_commands()
            action['res_id'] = wizard.id
        else:
            action['context'] = {'default_order_id': self.id}
        return action

    # ------------------------------------------------------------------
    # Schemes (buy X get Y free)
    # ------------------------------------------------------------------
    def action_apply_schemes(self):
        self._apply_schemes()
        return True

    def _apply_schemes(self):
        Scheme = self.env['sale.scheme']
        Line = self.env['sale.order.line']
        for order in self:
            if order.state not in ('draft', 'sent'):
                continue
            order.order_line.filtered('is_scheme_free').unlink()
            base_lines = order.order_line.filtered(
                lambda l: not l.display_type and not l.is_scheme_free and l.product_id
            )
            # lot qty already used by normal lines of this order
            used = {}
            for bl in base_lines.filtered('lot_id'):
                used[bl.lot_id.id] = used.get(bl.lot_id.id, 0.0) + bl.product_uom_qty
            vals_list = []
            for scheme in Scheme.search([]).filtered(lambda s: s._is_applicable(order)):
                total_qty = sum(base_lines.filtered(scheme._line_matches).mapped('product_uom_qty'))
                if total_qty < scheme.buy_qty:
                    continue
                times = int(total_qty // scheme.buy_qty) if scheme.repeat else 1
                free_qty = times * scheme.free_qty
                # free item also goes out of a lot (oldest first), split if needed
                for lot, qty in order._get_free_lot_allocation(
                        scheme.free_product_id, free_qty, used):
                    vals_list.append({
                        'order_id': order.id,
                        'product_id': scheme.free_product_id.id,
                        'product_uom_qty': qty,
                        'price_unit': lot.mrp or scheme.free_product_id.lst_price,
                        'discount': 100.0,
                        'scheme_id': scheme.id,
                        'is_scheme_free': True,
                        'lot_id': lot.id,
                    })
            if vals_list:
                Line.create(vals_list)
        return True

    def _get_free_lot_allocation(self, product, qty, used):
        """Pick lots (oldest stock first) for a free product.
        Returns [(lot, qty)]; lot is empty when the product is not lot tracked
        or when the stock is not enough for the remaining qty.
        `used` = {lot_id: qty already taken on this order}, updated here."""
        self.ensure_one()
        Lot = self.env['stock.lot']
        if product.tracking == 'none':
            return [(Lot, qty)]
        domain = [
            ('product_id', '=', product.id),
            ('location_id.usage', '=', 'internal'),
            ('lot_id', '!=', False),
            ('quantity', '>', 0),
        ]
        if self.warehouse_id:
            domain.append(('location_id', 'child_of', self.warehouse_id.view_location_id.id))
        available = {}
        for quant in self.env['stock.quant'].search(domain, order='in_date, id'):
            entry = available.setdefault(quant.lot_id.id, [quant.lot_id, 0.0])
            entry[1] += quant.quantity - quant.reserved_quantity
        result = []
        remaining = qty
        for lot, avail in available.values():
            avail -= used.get(lot.id, 0.0)
            if avail <= 0:
                continue
            take = min(avail, remaining)
            result.append((lot, take))
            used[lot.id] = used.get(lot.id, 0.0) + take
            remaining -= take
            if remaining <= 0:
                break
        if remaining > 0:
            result.append((Lot, remaining))
        return result

    def action_confirm(self):
        # make sure the schemes are up to date before confirming
        self.filtered(lambda o: o.state in ('draft', 'sent'))._apply_schemes()
        return super().action_confirm()

    # ------------------------------------------------------------------
    # Confirm & Pay: confirm the order, make + post the invoice and open
    # the split payment popup. The delivery stays pending (driver delivers).
    # ------------------------------------------------------------------
    def action_confirm_and_pay(self):
        self.ensure_one()
        if self.state not in ('draft', 'sent'):
            raise UserError(_('Only a draft quotation can be confirmed.'))
        res = self.action_confirm()
        if isinstance(res, dict):
            # a standard popup (warning / wizard) came up, let it finish first
            return res
        if not self.order_line.filtered(lambda l: l.qty_to_invoice > 0):
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Order confirmed'),
                    'message': _(
                        'Nothing to invoice yet. Set the product Invoicing Policy '
                        'to "Ordered quantities" to bill at confirmation.'
                    ),
                    'type': 'warning',
                    'sticky': False,
                },
            }
        invoice = self._create_invoices()
        invoice.action_post()
        if invoice._mattress_amount_to_pay() > 0:
            return invoice.action_open_split_payment()
        return True

    # ------------------------------------------------------------------
    # Reserve the same lot in delivery which was selected on the line
    # ------------------------------------------------------------------
    def _action_confirm(self):
        res = super()._action_confirm()
        for line in self.order_line.filtered('lot_id'):
            moves = line.move_ids.filtered(
                lambda m: m.state in ('confirmed', 'partially_available', 'assigned')
            )
            for move in moves:
                try:
                    with self.env.cr.savepoint():
                        move._do_unreserve()
                        move._update_reserved_quantity(
                            move.product_uom_qty,
                            move.location_id,
                            lot_id=line.lot_id,
                            strict=False,
                        )
                        move._recompute_state()
                except Exception:
                    _logger.exception(
                        'Could not reserve lot %s for %s, standard reservation used.',
                        line.lot_id.display_name, line.order_id.name,
                    )
                    move._action_assign()
        return res
