{
    'name': 'Batch + Serial Pricing',
    'version': '20.0.1.0.0',
    'summary': 'Article > Batch (cost/selling price) > Serial tracking with batch-wise reporting',
    'category': 'Inventory',
    'author': 'Refresh Mattress',
    'depends': ['stock', 'sale_stock', 'purchase'],
    'data': [
        'security/ir.access.csv',
        'views/article_views.xml',
        'views/batch_views.xml',
        'views/lot_views.xml',
        'views/product_sale_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
