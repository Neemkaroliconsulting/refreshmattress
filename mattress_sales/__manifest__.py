{
    'name': 'Mattress Sales: Lot MRP, Customer Type Discount and Schemes',
    'version': '20.0.1.0.0',
    'category': 'Sales',
    'summary': 'Lot wise MRP, variant/lot popup, customer type discount, free-item schemes',
    'depends': ['sale_management', 'sale_stock', 'stock', 'account'],
    'data': [
        'security/ir.access.csv',
        'data/customer_type_data.xml',
        'views/customer_type_views.xml',
        'views/sale_scheme_views.xml',
        'views/res_partner_views.xml',
        'views/stock_lot_views.xml',
        'views/stock_move_line_views.xml',
        'wizard/lot_select_wizard_views.xml',
        'views/sale_order_views.xml',
        'views/stock_move_line_views.xml',
        'views/account_move_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'mattress_sales/static/src/js/sale_product_field_patch.js',
            'mattress_sales/static/src/js/account_move_add_line_patch.js',
            
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
