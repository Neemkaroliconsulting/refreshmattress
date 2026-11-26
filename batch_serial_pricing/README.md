# Batch + Serial Pricing (Odoo 20)
Article -> Batch (cost, selling price) -> Serial numbers.

1. Install module. Enable Settings > Inventory > Lots & Serial Numbers.
2. Product: Tracking = By Unique Serial Number, set Article No.
3. Inventory > Products > Batches: create batch (e.g. 5343-2024, cost 10000, selling 10000).
4. Receipt: enter serial numbers, then set Batch on the serial (Lots/Serial Numbers list, or Batch form > Serial Numbers tab).
5. Sale Order line: choose Batch -> price auto-fills. Delivery only accepts serials of that batch.
6. Report: Inventory > Reporting > Batch Report (search Article no.).
