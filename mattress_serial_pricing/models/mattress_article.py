from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MattressArticle(models.Model):
    _name = "mattress.article"
    _description = "Mattress Article"
    _order = "article_code"

    name = fields.Char(required=True)
    article_code = fields.Char(string="Article No.", required=True, index=True)
    product_tmpl_ids = fields.Many2many(
        "product.template", string="Products",
        help="All products that belong to this article.",
    )
    batch_ids = fields.One2many("mattress.batch", "article_id", string="Batches")
    lot_ids = fields.One2many("stock.lot", "mattress_article_id", string="Serial Numbers")
    batch_count = fields.Integer(compute="_compute_counts")
    serial_count = fields.Integer(compute="_compute_counts")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("article_code_company_uniq", "unique(article_code, company_id)",
         "Article number must be unique per company."),
    ]

    @api.depends("batch_ids", "lot_ids")
    def _compute_counts(self):
        for article in self:
            article.batch_count = len(article.batch_ids)
            article.serial_count = len(article.lot_ids)

    @api.constrains("product_tmpl_ids")
    def _check_product_in_one_article(self):
        for article in self:
            if not article.product_tmpl_ids:
                continue
            clash = self.with_context(active_test=False).search([
                ("id", "!=", article.id),
                ("company_id", "=", article.company_id.id),
                ("product_tmpl_ids", "in", article.product_tmpl_ids.ids),
            ], limit=1)
            if clash:
                raise ValidationError(_(
                    "A product can belong to only one article. "
                    "It is already used in article %s.", clash.article_code))
