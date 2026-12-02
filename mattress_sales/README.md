# mattress_sales (Odoo 20)

Features
1. Lot wise MRP (stock.lot.mrp) + lot age in days
2. "Select Variant / Lot" popup on Sale Order: colour/size variants, lot, location, age, available qty, MRP, discount, net price
3. Customer Type (Dealer / Customer / Relative / VIP) with dynamic discount % (Sales > Configuration > Customer Types)
4. Schemes: buy X get Y free, multiple schemes. Applies to Customer Types OR Specific Customers (both empty = everyone). The free item is also given from a lot (oldest first, split across lots if needed) with that lot's MRP (Sales > Configuration > Schemes)
5. New customer from Sale Order: Mobile and Customer Type mandatory
6. Same lot reserved in delivery as selected on sale line (free scheme items too)
7. MRP column on Receipt operation lines: type the MRP with the lot, it is saved on the lot at validation; deliveries show that lot MRP

Setup: Sales > Configuration > Settings > enable "Discounts" so the Disc.% column is visible.
