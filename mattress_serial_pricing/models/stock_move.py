from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = "stock.move"

    mattress_article_id = fields.Many2one(
        "mattress.article", string="Article", compute="_compute_mattress_article_id",
    )
    mattress_batch_id = fields.Many2one(
        "mattress.batch", string="Batch", copy=False, index=True,
        domain="[('article_id', '=', mattress_article_id)]",
        help="New serial numbers created on this receipt line are linked to this batch.",
    )

    @api.depends("product_id")
    def _compute_mattress_article_id(self):
        templates = self.product_id.product_tmpl_id
        articles = self.env["mattress.article"].search([("product_tmpl_ids", "in", templates.ids)])
        for move in self:
            move.mattress_article_id = articles.filtered(
                lambda a: move.product_id.product_tmpl_id in a.product_tmpl_ids)[:1]

    @api.constrains("mattress_batch_id", "product_id")
    def _check_mattress_batch(self):
        for move in self:
            batch = move.mattress_batch_id
            if batch and move.product_id.product_tmpl_id not in batch.article_id.product_tmpl_ids:
                raise ValidationError(_(
                    "Batch %(batch)s belongs to article %(article)s, which does not include product %(product)s.",
                    batch=batch.display_name,
                    article=batch.article_id.article_code,
                    product=move.product_id.display_name,
                ))

    @api.model
    def _prepare_merge_moves_distinct_fields(self):
        # Receipt lines of the same product but different batches must stay separate.
        return super()._prepare_merge_moves_distinct_fields() + ["mattress_batch_id"]
