from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    mattress_article_id = fields.Many2one(
        "mattress.article", string="Article", related="lot_id.mattress_article_id",
        store=True, readonly=True,
    )
    mattress_batch_id = fields.Many2one(
        "mattress.batch", string="Batch", related="lot_id.mattress_batch_id",
        store=True, readonly=True,
    )
    mattress_currency_id = fields.Many2one(
        "res.currency", string="Mattress Currency",
        related="company_id.currency_id", readonly=True,
    )
    mattress_selling_value = fields.Monetary(
        string="Selling Value", compute="_compute_mattress_values", store=True,
        currency_field="mattress_currency_id",
    )
    mattress_cost_value = fields.Monetary(
        string="Cost Value", compute="_compute_mattress_values", store=True,
        currency_field="mattress_currency_id", groups="stock.group_stock_manager",
    )

    @api.depends("quantity", "mattress_batch_id.selling_price", "mattress_batch_id.cost_price")
    def _compute_mattress_values(self):
        for quant in self:
            batch = quant.mattress_batch_id.sudo()
            quant.mattress_selling_value = quant.quantity * batch.selling_price
            quant.mattress_cost_value = quant.quantity * batch.cost_price
