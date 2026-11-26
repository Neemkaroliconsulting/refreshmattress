from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MattressArticle(models.Model):
    _name = "mattress.article"
    _description = "Mattress Article"
    _order = "article_code"

    name = fields.Char(required=True)
    article_code = fields.Char(required=True, index=True)
    product_id = fields.Many2one(
        "product.product", string="Product Variant", required=True,
        ondelete="restrict", index=True,
    )
    mrp_year = fields.Integer(string="MRP Year")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
    )
    active = fields.Boolean(default=True)
    lot_ids = fields.One2many("stock.lot", "mattress_article_id", string="Serial Numbers")
    serial_count = fields.Integer(compute="_compute_serial_count")

    _sql_constraints = [
        ("article_code_company_uniq", "unique(article_code, company_id)",
         "Article code must be unique per company."),
    ]

    @api.depends("lot_ids")
    def _compute_serial_count(self):
        for article in self:
            article.serial_count = len(article.lot_ids)

    @api.constrains("mrp_year")
    def _check_mrp_year(self):
        for article in self:
            if article.mrp_year and not 1900 <= article.mrp_year <= 2200:
                raise ValidationError(_("Enter a valid MRP year."))
