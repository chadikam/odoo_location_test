from datetime import date, timedelta

from odoo import models, fields, api

class Encaissement(models.Model):
    _name = 'encaissement'
    _description = 'Encaissement'
    _inherit = ['mail.thread']
    _rec_name = "contrat_id"

    contrat_id = fields.Many2one('location.contrat', string='Contrat', required=True)
    type_encaissement = fields.Selection([
        ('espece', 'Espece'),
        ('cheque', 'Cheque'),
        ('virement', 'Virement')
    ], string='Type Encaissement', required=True)
    client_id1 = fields.Many2one('location.client', string='Client')
    description = fields.Text('Informations supplémentaires', help='Informations supplémentaires')

    # Fields for cheques
    cheque_num = fields.Char(string='Cheque Number')
    titulaire = fields.Char(string='Titulaire')
    ccp = fields.Char(string='CCP')
    banque = fields.Char(string='Banque')
    echeance = fields.Date(string='Echeance')
    status_cheque = fields.Selection([
        ('en_attente', 'En Attente'),
        ('en_banque', 'En Banque'),
        ('paye', 'Payé'),
        ('annulle', 'Annullé')
    ], string='Etat Cheque', default='en_attente')

    # Fields for virements
    virement_en_banque = fields.Boolean(string='En Banque')
    virement_paye = fields.Boolean(string='Paye')
    virement_retour = fields.Boolean(string='Retour')

    is_cheque_selected = fields.Boolean(compute='_compute_is_cheque_selected', store=False)
    is_espece_selected = fields.Boolean(compute='_compute_is_espece_selected', store=False)
    is_virement_selected = fields.Boolean(compute='_compute_is_virement_selected', store=False)

    montant_cheque = fields.Float('Montant cheque')
    montant_espece = fields.Float('Montant Espece')
    montant_virement = fields.Float('Montant Virement')
    montant_details_virement = fields.Selection([
        ('en_attente', 'En Attente'),
        ('en_banque', 'En Banque'),
        ('paye', 'Payé'),
        ('annulle', 'Annullé')
    ], string='Etat Virement', default='en_attente')

    cheque_details = fields.Char(compute='_compute_cheque_details', string='Montant Cheque')
    espece_details = fields.Char(compute='_compute_espece_details', string='Montant Espece')
    virement_details = fields.Char(compute='_compute_virement_details', string='Montant Virement')

    @api.depends('type_encaissement')
    def _compute_is_cheque_selected(self):
        for record in self:
            record.is_cheque_selected = record.type_encaissement == 'cheque'

    @api.depends('type_encaissement')
    def _compute_is_espece_selected(self):
        for record in self:
            record.is_espece_selected = record.type_encaissement == 'espece'

    @api.depends('type_encaissement')
    def _compute_is_virement_selected(self):
        for record in self:
            record.is_virement_selected = record.type_encaissement == 'virement'

    @api.onchange('contrat_id')
    def _onchange_contrat(self):
        if self.contrat_id:
            self.client_id1 = self.contrat_id.client_id

    montant_total1 = fields.Float('Montant total',readonly=True, help='Montant total de la location')

    @api.onchange('contrat_id')
    def _onchange_contrat1(self):
        if self.contrat_id:
            self.montant_total1 = self.contrat_id.montant_total

    @api.depends('status_cheque')
    def _compute_cheque_details(self):
        for record in self:
            if record.type_encaissement == 'cheque':
                record.cheque_details = f"{record.montant_cheque or 0.0}"
            else:
                record.cheque_details = '-'

    @api.depends('montant_espece')
    def _compute_espece_details(self):
        for record in self:
            if record.type_encaissement == 'espece':
                record.espece_details = f"{record.montant_espece or 0.0}"
            else:
                record.espece_details = '-'

    @api.depends('montant_details_virement')
    def _compute_virement_details(self):
        for record in self:
            if record.type_encaissement == 'virement':
                record.virement_details = f"{record.montant_virement or 0.0}"
            else:
                record.virement_details = '-'

    def set_status_annulle(self):
        self.status_cheque = 'annulle'
        self.montant_cheque = 0.0

    def set_status_annulle1(self):
        self.montant_details_virement = 'annulle'
        self.montant_virement = 0.0

    @api.model
    def save_and_close(self, vals):
        """Save the appointment with provided values and close the form."""
        # Your save logic here
        self.write(vals)
        return {'type': 'ir.actions.act_window_close'}

# New computed field to check if any changes have been made

    # New computed field to check if any changes have been made
    has_changes = fields.Boolean(compute='_compute_has_changes', store=True)

    @api.depends('contrat_id', 'type_encaissement', 'client_id1', 'description', 'cheque_num', 'titulaire', 'ccp',
                 'banque', 'echeance', 'status_cheque', 'virement_en_banque', 'virement_paye', 'virement_retour',
                 'is_cheque_selected', 'is_espece_selected', 'is_virement_selected', 'montant_cheque', 'montant_espece',
                 'montant_virement', 'montant_details_virement', 'cheque_details', 'espece_details', 'virement_details')
    def _compute_has_changes(self):
        for record in self:
            # Compare the current values with the original values to determine if there have been changes
            has_changes = any(record[field] != record._origin[field] for field in [
                'contrat_id', 'type_encaissement', 'client_id1', 'description', 'cheque_num', 'titulaire', 'ccp',
                'banque', 'echeance', 'status_cheque',
                'virement_en_banque', 'virement_paye', 'virement_retour', 'is_cheque_selected', 'is_espece_selected',
                'is_virement_selected',
                'montant_cheque', 'montant_espece', 'montant_virement', 'montant_details_virement', 'cheque_details',
                'espece_details', 'virement_details'])
            record.has_changes = has_changes


