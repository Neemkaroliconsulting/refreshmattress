from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MattressBatch(models.Model):
    _name = "mattress.batch"
    _description = "Mattress Batch"
    _order = "article_id, batch_year desc, id desc"

    name = fields.Char(string="Batch", required=True,
                       help="For example 2024, or 2024-B2 if there are several batches in a year.")
    article_id = fields.Many2one(
        "mattress.article", string="Article", required=True,
        ondelete="restrict", index=True,
    )
    batch_year = fields.Integer(string="Year")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        "res.currency", string="Batch Currency",
        related="company_id.currency_id", readonly=True,
    )
    cost_price = fields.Monetary(
        string="Cost Price", currency_field="currency_id",
        groups="stock.group_stock_manager",
        help="Purchase cost of this batch. Information only: accounting cost is still "
             "governed by Odoo inventory valuation.",
    )
    selling_price = fields.Monetary(string="Selling Price", currency_field="currency_id")
    active = fields.Boolean(default=True)
    lot_ids = fields.One2many("stock.lot", "mattress_batch_id", string="Serial Numbers")
    serial_count = fields.Integer(compute="_compute_serial_count")

    _batch_article_name_uniq = models.Constraint(
        "UNIQUE (article_id, name)",
        "This batch already exists for the article.",
    )

    @api.depends("article_id.article_code", "name")
    def _compute_display_name(self):
        for batch in self:
            if batch.article_id:
                batch.display_name = "%s / %s" % (batch.article_id.article_code, batch.name or "")
            else:
                batch.display_name = batch.name or ""

    @api.depends("lot_ids")
    def _compute_serial_count(self):
        for batch in self:
            batch.serial_count = len(batch.lot_ids)

    @api.constrains("cost_price", "selling_price")
    def _check_prices(self):
        for batch in self.sudo():
            if batch.cost_price < 0 or batch.selling_price < 0:
                raise ValidationError(_("Cost and selling price cannot be negative."))
