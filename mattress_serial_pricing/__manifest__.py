{
    "name": "Mattress Article, Batch and Serial Pricing",
    "version": "20.0.2.0.0",
    "category": "Inventory/Inventory",
    "summary": "Article -> Batch (cost/selling price) -> Serial number",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["stock", "sale_management"],
    "data": [
        "security/ir.access.csv",
        "views/mattress_article_views.xml",
        "views/mattress_batch_views.xml",
        "views/stock_lot_views.xml",
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": True,
}

