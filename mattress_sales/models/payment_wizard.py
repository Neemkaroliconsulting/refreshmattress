from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class MattressPaymentWizard(models.TransientModel):
    _name = 'mattress.payment.wizard'
    _description = 'Split Payment'

    move_id = fields.Many2one('account.move', required=True, readonly=True)
    currency_id = fields.Many2one(related='move_id.currency_id')
    company_id = fields.Many2one(related='move_id.company_id')
    already_paid = fields.Monetary(
        compute='_compute_amount_due', currency_field='currency_id',
        string='Already Paid (not yet matched with bank)',
    )
    amount_due = fields.Monetary(
        compute='_compute_amount_due', currency_field='currency_id', string='Amount Due'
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
    next_amount = fields.Monetary(
        compute='_compute_remaining', currency_field='currency_id',
        help='Amount proposed on the next payment line.',
    )

    @api.depends(
        'move_id.amount_residual',
        'move_id.reconciled_payment_ids.amount',
        'move_id.reconciled_payment_ids.state',
        'move_id.reconciled_payment_ids.is_matched',
        'move_id.reconciled_payment_ids.is_reconciled',
    )
    def _compute_amount_due(self):
        for wiz in self:
            move = wiz.move_id
            to_pay = move._mattress_amount_to_pay() if move else 0.0
            wiz.amount_due = to_pay
            wiz.already_paid = max(move.amount_residual - to_pay, 0.0) if move else 0.0

    @api.depends('line_ids.amount', 'amount_due')
    def _compute_remaining(self):
        for wiz in self:
            paying = sum(wiz.line_ids.mapped('amount'))
            wiz.amount_paying = paying
            wiz.remaining = wiz.amount_due - paying
            wiz.next_amount = max(wiz.amount_due - paying, 0.0)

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
        if float_compare(total, self.amount_due,
                         precision_rounding=move.currency_id.rounding) > 0:
            raise UserError(_(
                'Total payment %(total)s is more than the amount due %(due)s.',
                total=total, due=self.amount_due,
            ))
        Register = self.env['account.payment.register'].with_context(
            active_model='account.move',
            active_ids=move.ids,
            dont_redirect_to_payments=True,
        )
        for line in lines:
            vals = {
                'journal_id': line.journal_id.id,
                'amount': line.amount,
                'payment_date': self.payment_date,
                'communication': line.reference or move.name,
            }
            if line.payment_method_line_id:
                vals['payment_method_line_id'] = line.payment_method_line_id.id
            register = Register.create(vals)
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
    available_method_ids = fields.Many2many(
        'account.payment.method.line', compute='_compute_available_methods'
    )
    payment_method_line_id = fields.Many2one(
        'account.payment.method.line',
        string='Payment Method',
        compute='_compute_payment_method_line_id',
        store=True,
        readonly=False,
        domain="[('id', 'in', available_method_ids)]",
    )
    amount = fields.Monetary(currency_field='currency_id')
    reference = fields.Char(string='Reference')

    @api.depends('journal_id')
    def _compute_available_methods(self):
        for line in self:
            line.available_method_ids = (
                line.journal_id._get_available_payment_method_lines('inbound')
                if line.journal_id else False
            )

    @api.depends('journal_id')
    def _compute_payment_method_line_id(self):
        for line in self:
            available = (
                line.journal_id._get_available_payment_method_lines('inbound')
                if line.journal_id else False
            )
            if available and line.payment_method_line_id in available:
                continue
            line.payment_method_line_id = available[:1] if available else False
