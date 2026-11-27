from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools import float_compare


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    lot_id = fields.Many2one(
        "stock.lot", string="Lot", copy=False, index=True,
        domain="[('product_id', '=', product_id), ('product_qty', '>', 0)]",
    )
    lot_available_qty = fields.Float(
        string="Lot Available", compute="_compute_lot_available_qty",
        digits="Product Unit",
        help="On-hand quantity of the lot minus quantity still to be delivered on other confirmed orders.",
    )

    def _get_lot_available_qty(self):
        self.ensure_one()
        lot = self.lot_id
        if not lot:
            return 0.0
        domain = [("lot_id", "=", lot.id), ("state", "=", "sale")]
        if self._origin.id:
            domain.append(("id", "!=", self._origin.id))
        others = self.env["sale.order.line"].search(domain)
        committed = sum(l.product_uom_qty - l.qty_delivered for l in others)
        return lot.product_qty - committed

    @api.depends("lot_id", "product_uom_qty")
    def _compute_lot_available_qty(self):
        for line in self:
            line.lot_available_qty = line._get_lot_available_qty() if line.lot_id else 0.0

    @api.depends("lot_id")
    def _compute_price_unit(self):
        super()._compute_price_unit()
        for line in self:
            if line.lot_id and line.lot_id.lot_price and not line.invoice_lines:
                line.price_unit = line.lot_id.lot_price

    @api.onchange("lot_id", "product_uom_qty")
    def _onchange_lot_qty_warning(self):
        for line in self:
            if line.lot_id and not line.display_type:
                available = line._get_lot_available_qty()
                if float_compare(line.product_uom_qty, available, precision_digits=3) > 0:
                    return {"warning": {
                        "title": _("Not enough stock in lot"),
                        "message": _("Lot %(lot)s has only %(avail)s available.",
                                     lot=line.lot_id.name, avail=available),
                    }}

    @api.constrains("lot_id", "product_id", "product_uom_qty", "display_type")
    def _check_lot_qty(self):
        for line in self:
            lot = line.lot_id
            if not lot or line.order_id.state == "cancel":
                continue
            if line.display_type:
                raise ValidationError(_("A section or note cannot have a lot."))
            if lot.product_id != line.product_id:
                raise ValidationError(_(
                    "Lot %(lot)s does not belong to product %(product)s.",
                    lot=lot.name, product=line.product_id.display_name))
            remaining = line.product_uom_qty - line.qty_delivered
            available = line._get_lot_available_qty()
            if float_compare(remaining, available, precision_digits=3) > 0:
                raise ValidationError(_(
                    "Lot %(lot)s has only %(avail)s available, but %(qty)s requested.",
                    lot=lot.name, avail=available, qty=remaining))
