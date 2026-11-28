{
    "name": "Article Lot Pricing",
    "version": "20.0.1.3.0",
    "category": "Inventory/Inventory",
    "summary": "Article No. on product, MRP and cost per lot, live lot-wise stock report and lot selection on sale order",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["stock", "sale_management", "sale_stock", "purchase_stock"],
    "data": [
        "views/product_views.xml",
        "views/stock_lot_views.xml",
        "views/stock_move_line_views.xml",
        "views/sale_order_views.xml",
        "views/stock_quant_report_views.xml",
        "report/count_sheet.xml",
    ],
    "installable": True,
    "application": False,
}
