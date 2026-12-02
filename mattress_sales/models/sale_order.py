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
            vals_list = []
            for scheme in Scheme.search([]).filtered(lambda s: s._is_applicable(order)):
                total_qty = sum(base_lines.filtered(scheme._line_matches).mapped('product_uom_qty'))
                if total_qty < scheme.buy_qty:
                    continue
                times = int(total_qty // scheme.buy_qty) if scheme.repeat else 1
                free_qty = times * scheme.free_qty
                vals_list.append({
                    'order_id': order.id,
                    'product_id': scheme.free_product_id.id,
                    'product_uom_qty': free_qty,
                    'price_unit': scheme.free_product_id.lst_price,
                    'discount': 100.0,
                    'scheme_id': scheme.id,
                    'is_scheme_free': True,
                })
            if vals_list:
                Line.create(vals_list)
        return True

    def action_confirm(self):
        # make sure the schemes are up to date before confirming
        self.filtered(lambda o: o.state in ('draft', 'sent'))._apply_schemes()
        return super().action_confirm()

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
