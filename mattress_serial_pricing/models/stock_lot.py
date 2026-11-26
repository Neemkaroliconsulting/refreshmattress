from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class StockLot(models.Model):
    _inherit = "stock.lot"

    mattress_article_id = fields.Many2one(
        "mattress.article", string="Mattress Article",
        index=True, ondelete="restrict",
        domain="[('product_id', '=', product_id)]",
    )
    mattress_mrp = fields.Monetary(string="MRP", currency_field="company_currency_id")
    mattress_selling_price = fields.Monetary(
        string="Serial Selling Price", currency_field="company_currency_id",
    )
    company_currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", readonly=True,
    )
    mattress_cost_note = fields.Char(
        string="Purchase Cost Reference",
        help="Informational only. Accounting inventory cost remains governed by Odoo valuation layers.",
    )

    @api.constrains("mattress_article_id", "product_id")
    def _check_article_product(self):
        for lot in self:
            if lot.mattress_article_id and lot.mattress_article_id.product_id != lot.product_id:
                raise ValidationError(_("The selected article belongs to a different product variant."))

    @api.constrains("mattress_mrp", "mattress_selling_price")
    def _check_prices(self):
        for lot in self:
            if lot.mattress_mrp < 0 or lot.mattress_selling_price < 0:
                raise ValidationError(_("MRP and selling price cannot be negative."))
