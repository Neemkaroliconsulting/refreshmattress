from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    article_no = fields.Char(
        string="Article No.", index=True, copy=False,
        help="Several products can share the same article number.",
    )
