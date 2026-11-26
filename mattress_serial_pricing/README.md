# Mattress Serial Pricing (Odoo 20)

## What this starter module provides
- Article master linked to a specific `product.product` variant.
- Extends Odoo `stock.lot` (used for serial numbers when the product is configured for unique serial tracking).
- Stores an MRP and a serial-specific selling price on each serial.
- Adds serial selection to sales order lines and copies the serial selling price into `price_unit`.
- Keeps native Odoo stock lots, reservations, deliveries and valuation as the inventory backbone.

## Important limitations / production checklist
This is an implementation starter, not a fully production-certified accounting module.
1. Configure the mattress product tracking as **By Unique Serial Number**. Do not use By Lots for this workflow.
2. Create one `mattress.article` per article code and link it to the exact product variant.
3. Receive each physical mattress with its own unique serial number. Assign its article, MRP and selling price on the serial/lot record.
4. The `mattress_cost_note` field is informational only. It does NOT set accounting cost. Odoo's stock valuation layers remain the source of truth for inventory cost.
5. Serial-wise purchase cost valuation requires testing and possibly additional customization for the exact Odoo 20 edition, costing method, landed costs, vendor bills and valuation configuration. Do not use this starter as proof of per-serial accounting valuation.
6. Sales line serial selection is a quotation-time selection helper. Before production, implement/verify reservation synchronization so the selected serial is the same `lot_id` on the outgoing `stock.move.line`; standard reservation may otherwise choose another available serial.
7. Add server-side checks for serial availability, duplicate serial selection across active orders, refunds/returns, cancelled orders, multi-company access, pricelist/tax behavior and price-change audit.
8. Test in a staging database with the exact Odoo 20 build before installing in production. View inheritance/menu XML can require small adjustments depending on edition and installed apps.

## Suggested functional test
- Create a product variant with tracking = By Unique Serial Number.
- Create article CCG-2024 linked to that variant.
- Receive serials M001/M002/M003 and assign article + MRP + selling price.
- Create a quotation, select a serial, and verify the line price is copied.
- Validate reservation/delivery behavior in staging and verify valuation layers in Inventory Valuation.

## Install
Copy this folder into an addons path, restart Odoo, update Apps List, install **Mattress Serial Pricing**.
