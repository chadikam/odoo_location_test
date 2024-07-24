# -*- coding: utf-8 -*-

{
    'name': 'Location test',
    'version': '1.0',
    'summary': 'Location test',
    'description': """Location test.""",
    'category': 'Location',
    'sequence': -99,
    'author': 'Chadi Kammoun & Salim Boussaid',
    'company': 'IA4MED',
    'maintainer': 'Chadi Kammoun & Salim Boussaid',
    'depends': ['base', 'portal', 'utm', 'mail', 'l10n_co','board'],
    'data': [
        'views/client_view.xml',
        'views/vehicle_view.xml',
        'views/contrat_views.xml',
        'views/checklist.xml',
        'views/encaissement_views.xml',
        'views/maintenance_view.xml',  # Added comma here
        'views/vehicle_kanban_views.xml',
        'views/fournisseur_view.xml',
        'views/service_view.xml',
        'wizard/whatsapp_message_wizard_views.xml',
        'security/security.xml',
        'data/data.xml',  # Add this line
        'security/ir.model.access.csv',
        'views/sub_view.xml',

    ],



    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
