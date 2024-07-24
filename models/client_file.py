from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
import re
from datetime import date, timedelta


class Patient(models.Model):
    _name = "location.client"
    _inherit = ['mail.thread']
    _rec_name = "client_name"

    client_serial = fields.Char('CIN', index=True,store=True, Placeholder='Numéro carte identité nationale')
    passport = fields.Char('Passport', index=True,store=True, Placeholder='Numéro Passport')
    client_prenom = fields.Char('Prénom', required=True, help='Prénom')
    client_nom = fields.Char('Nom', required=True, help='Nom')
    client_name = fields.Char('Nom complet', compute='_compute_patient_name', store=True, readonly=True)
    contact_number = fields.Char('Numéro de téléphone', tracking=True, help='Numéro de téléphone')
    state = fields.Char(tracking=True, help='Adresse')
    city = fields.Char(tracking=True, help='Adresse')
    gender = fields.Selection([
        ('homme', 'Homme'),
        ('femme', 'Femme'),
    ], string="Sexe", default='homme', tracking=True)
    date_of_birth2 = fields.Date('Date de naissance', default=date.today())
    age = fields.Char('Âge', compute='compute_age', store=True)
    mail = fields.Char('Mail', help='Mail')
    permis_de_conduire = fields.Char('Num Permis de conduire', help='Permis de conduire',required=True)
    date_of_birth = fields.Date('Valable au', default=date.today(), required=True)
    Type_permis = fields.Selection([
        ('A1', 'A1'),
        ('A', 'A'),
        ('B', 'B'),
        ('B+E', 'B+E'),
        ('C', 'C'),
        ('C+E', 'C+E'),
        ('D', 'D'),
        ('D1', 'D1'),
        ('D+E', 'D+E'),
        ('H', 'H'),
    ], required=True, string="Type permis", default='A1', tracking=True)
    description = fields.Text('Details', help='Informations sur le client')

    client_contract_ids = fields.One2many('location.contrat', 'client_id', string="Historique",
                                              readonly=True)
    total_montant = fields.Float(string='Montant Total', compute='_compute_total_montant', store=True)

    @api.depends('client_contract_ids.montant_total')
    def _compute_total_montant(self):
        for record in self:
            record.total_montant = sum(contract.montant_total for contract in record.client_contract_ids)

    @api.constrains('permis_de_conduire')
    def _check_carte_id(self):
        for record in self:
            if record.permis_de_conduire:
                # Check if the carte_id contains only digits
                if not record.permis_de_conduire.isdigit():
                    raise ValidationError("Le numéro de permis de conduire ne peut contenir que des chiffres.")

    @api.constrains('client_serial')
    def _check_patient_serial(self):
        for record in self:
            if record.client_serial and not record.client_serial.isdigit():
                raise ValidationError("Le numéro de CIN ne peut contenir que des chiffres.")



    @api.constrains('client_prenom', 'client_nom')
    def _check_characters_only(self):
        for record in self:
            fields_to_check = [
                record.client_prenom,
                record.client_nom,
            ]
            for field_value in fields_to_check:
                if field_value and not field_value.replace(" ", "").isalpha():
                    raise ValidationError("Les champs ne peuvent contenir que des caractères alphabétiques.")

    @api.constrains('contact_number')
    def _check_contact_number(self):
        for record in self:
            if record.contact_number:
                # Check if the contact_number contains only digits and has a length of 8
                if not re.match("^[0-9]{8}$", record.contact_number):
                    raise ValidationError("Le numéro de téléphone doit contenir exactement 8 chiffres.")


    @api.depends('client_prenom', 'client_nom')
    def _compute_patient_name(self):
        """Compute the patient's full name based on first name and last name."""
        for record in self:
            if record.client_prenom and record.client_nom:
                record.client_name = f"{record.client_prenom} {record.client_nom}"
            else:
                record.client_name = ""

    @api.depends('date_of_birth2')
    def compute_age(self):
        try:

            age = date.today() - self.date_of_birth2
            age_in_years = age.days // 365.2425
            self.age = str(age_in_years) + " ans"
        except:
            pass

    @api.model
    def create(self, vals):

        # Check if a patient with the same name and date of birth already exists
        existing_patient = self.env['location.client'].search([('client_serial', '=', vals.get('client_serial')),
                                                               ])
        if existing_patient:
            raise ValidationError(_("Un client avec le meme CIN existe!"))

        res = super(Patient, self).create(vals)
        return res

    payment_ids = fields.One2many('encaissement', 'client_id1', string="Details payment")

    def open_contract_form(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Contrat'),
            'view_mode': 'form',
            'res_model': 'location.contrat',
            'context': {
                'default_client_id': self.id,
                'default_name': self.client_name,
            },
            'target': 'new',  # Opens the form view in a modal window
        }

    def open_contract_count(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contrats',
            'view_mode': 'tree,form',
            'res_model': 'location.contrat',
            'domain': [('client_id', '=', self.id)],
        }

    def send_msg(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Whatsapp Message'),
            'res_model': 'whatsapp.message.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {'default_user_id': self.id},
        }

    front_image = fields.Binary(string='Cin Avant')
    rear_image = fields.Binary(string='Cin Arrière')
    left_image = fields.Binary(string='Permit Avant')
    right_image = fields.Binary(string='Permit Arrière')


