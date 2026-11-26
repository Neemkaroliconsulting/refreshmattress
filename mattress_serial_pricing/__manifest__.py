
{
    "name": "Mattress Serial Pricing",
    "version": "20.0.1.0.0",
    "category": "Inventory/Inventory",
    "summary": "Article-wise grouping and serial-wise MRP and selling price",
    "author": "Custom",
    "license": "LGPL-3",

    "depends": [
        "stock",
        "sale_management",
        "purchase_stock",
        "account",
    ],

    "data": [
    "security/ir.model.access.csv",   # <-- pehle ir.access.csv tha
    "views/mattress_article_views.xml",
    "views/stock_lot_views.xml",
    "views/sale_order_views.xml",
],

    "installable": True,
    "application": True,
}
