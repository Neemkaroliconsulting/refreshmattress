from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class StockLot(models.Model):
    _inherit = "stock.lot"

    mattress_batch_id = fields.Many2one(
        "mattress.batch", string="Batch", index=True, ondelete="restrict",
        domain="[('article_id.product_tmpl_ids.product_variant_ids', 'in', [product_id])]",
    )
    mattress_article_id = fields.Many2one(
        "mattress.article", string="Article", related="mattress_batch_id.article_id",
        store=True, readonly=True,
    )
    mattress_batch_currency_id = fields.Many2one(
        "res.currency", string="Batch Currency",
        related="mattress_batch_id.currency_id", readonly=True,
    )
    mattress_batch_selling_price = fields.Monetary(
        string="Selling Price", related="mattress_batch_id.selling_price",
        currency_field="mattress_batch_currency_id", readonly=True,
    )
    mattress_batch_cost_price = fields.Monetary(
        string="Cost Price", related="mattress_batch_id.cost_price",
        currency_field="mattress_batch_currency_id", readonly=True,
        groups="stock.group_stock_manager",
    )

    @api.constrains("mattress_batch_id", "product_id")
    def _check_batch_product(self):
        for lot in self:
            if lot.mattress_batch_id and lot.product_id.product_tmpl_id not in lot.mattress_batch_id.article_id.product_tmpl_ids:
                raise ValidationError(_(
                    "Product %(product)s is not part of article %(article)s.",
                    product=lot.product_id.display_name,
                    article=lot.mattress_batch_id.article_id.article_code,
                ))
