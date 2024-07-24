from odoo import models, fields

class Constructeur(models.Model):
    _name = 'constructeur'
    _description = 'Constructeur'

    name = fields.Char(string="Constructeur", required=True)
