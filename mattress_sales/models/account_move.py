from odoo import _, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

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
