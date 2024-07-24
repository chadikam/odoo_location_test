from odoo import models, fields

class Service(models.Model):
    _name = 'service'
    _description = 'Service'

    name = fields.Char(string="Service", required=True)
