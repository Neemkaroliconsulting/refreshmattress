from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    mrp = fields.Float(
        string='MRP', digits='Product Price', copy=False,
        help='Receipt: enter the MRP of the lot here, it is saved on the lot '
             'when the receipt is validated. Delivery: shows the MRP of the lot.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # delivery / internal lines get the MRP of their lot automatically
        for line in lines:
            if line.lot_id and not line.mrp and line.lot_id.mrp:
                line.mrp = line.lot_id.mrp
        return lines

    @api.onchange('lot_id')
    def _onchange_lot_id_mrp(self):
        for line in self:
            if line.lot_id and line.lot_id.mrp:
                line.mrp = line.lot_id.mrp

    def _action_done(self):
        res = super()._action_done()
        # receipt: MRP typed on the line is stored on the (new or existing) lot
        for line in self.exists():
            if (line.lot_id and line.mrp
                    and line.picking_id.picking_type_id.code == 'incoming'
                    and line.lot_id.mrp != line.mrp):
                line.lot_id.mrp = line.mrp
        return res
