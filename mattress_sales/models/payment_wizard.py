from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class MattressPaymentWizard(models.TransientModel):
    _name = 'mattress.payment.wizard'
    _description = 'Split Payment'

    move_id = fields.Many2one('account.move', required=True, readonly=True)
    currency_id = fields.Many2one(related='move_id.currency_id')
    company_id = fields.Many2one(related='move_id.company_id')
    amount_due = fields.Monetary(
        related='move_id.amount_residual', currency_field='currency_id', string='Amount Due'
    )
    payment_date = fields.Date(
        string='Payment Date', default=fields.Date.context_today, required=True
    )
    line_ids = fields.One2many(
        'mattress.payment.wizard.line', 'wizard_id', string='Payments'
    )
    amount_paying = fields.Monetary(
        compute='_compute_remaining', currency_field='currency_id', string='Paying Now'
    )
    remaining = fields.Monetary(
        compute='_compute_remaining', currency_field='currency_id', string='Remaining'
    )

    @api.depends('line_ids.amount', 'amount_due')
    def _compute_remaining(self):
        for wiz in self:
            paying = sum(wiz.line_ids.mapped('amount'))
            wiz.amount_paying = paying
            wiz.remaining = wiz.amount_due - paying

    def action_create_payments(self):
        self.ensure_one()
        move = self.move_id
        lines = self.line_ids.filtered(lambda l: l.amount)
        if not lines:
            raise UserError(_('Please enter at least one payment.'))
        if any(l.amount < 0 for l in lines):
            raise UserError(_('Payment amount cannot be negative.'))
        if any(not l.journal_id for l in lines):
            raise UserError(_('Please select a journal (Cash / UPI / Bank / Card) on every line.'))
        total = sum(lines.mapped('amount'))
        if float_compare(total, move.amount_residual,
                         precision_rounding=move.currency_id.rounding) > 0:
            raise UserError(_(
                'Total payment %(total)s is more than the amount due %(due)s.',
                total=total, due=move.amount_residual,
            ))
        Register = self.env['account.payment.register'].with_context(
            active_model='account.move',
            active_ids=move.ids,
            dont_redirect_to_payments=True,
        )
        for line in lines:
            register = Register.create({
                'journal_id': line.journal_id.id,
                'amount': line.amount,
                'payment_date': self.payment_date,
                'communication': line.reference or move.name,
            })
            register.action_create_payments()
        return {'type': 'ir.actions.act_window_close'}


class MattressPaymentWizardLine(models.TransientModel):
    _name = 'mattress.payment.wizard.line'
    _description = 'Split Payment Line'

    wizard_id = fields.Many2one(
        'mattress.payment.wizard', required=True, ondelete='cascade'
    )
    currency_id = fields.Many2one(related='wizard_id.currency_id')
    company_id = fields.Many2one(related='wizard_id.company_id')
    journal_id = fields.Many2one(
        'account.journal',
        string='Journal',
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]",
    )
    amount = fields.Monetary(currency_field='currency_id')
    reference = fields.Char(string='Reference')
