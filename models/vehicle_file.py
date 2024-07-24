from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
import re
from datetime import date


class vehicule(models.Model):
    _name = "location.vehicle"
    _inherit = ['mail.thread']
    _rec_name = "nom_vehicule"

    serie = fields.Char(string="Serie", required=True)
    constructeur_id = fields.Many2one('constructeur', string="Constructeur", required=True, ondelete='restrict')
    marque = fields.Char(string="Marque", required=True)

    nom_vehicule = fields.Char(string="Nom Vehicule", compute="_compute_nom_vehicule", store=True)

    @api.depends('constructeur_id', 'marque', 'serie')
    def _compute_nom_vehicule(self):
        for record in self:
            if record.constructeur_id and record.marque and record.serie:
                record.nom_vehicule = f"{record.constructeur_id.name} {record.marque} ({record.serie})"
            else:
                record.nom_vehicule = ''

    couleur = fields.Integer(string="Couleur", required=True)
    couleur2 = fields.Char(string="Couleur", required=True)
    numero_de_chassis = fields.Char(string="Numéro de Châssis", required=True)
    etat_actuelle = fields.Selection([
        ('libre', 'Libre'),
        ('reserve', 'Réservé'),
        ('en_panne', 'En Panne'),
        ('en_maintenance', 'En Maintenance'),
        ('bloquée', 'Bloquée'),
        ('sortie', 'Sortie')
    ], string="État Actuelle", default='libre', compute='_compute_etat_actuelle', store=True,tracking=True)

    kilometrage = fields.Integer(string="Kilométrage", required=True)
    updated_at = fields.Date(string="Updated At", default=date.today())
    assurance_date_fin = fields.Date(string="Assurance Date Fin", required=True, default=fields.date.today())
    visite_technique_date_fin = fields.Date(string="Visite Technique Date Fin", required=True, default=fields.date.today())
    vignette_date_fin = fields.Date(string="Vignette Date Fin", required=True, default=fields.date.today())
    visite_technique_prix = fields.Float(string="Visite Technique Prix", required=True)
    assurance_prix = fields.Float(string="Assurance Prix")
    vignette_prix = fields.Float(string="Vignette Prix", required=True)
    image = fields.Binary(string="Image")
    montant_par_jour = fields.Float(string="Prix par jour", required=True)
    vehicle_contract_ids = fields.One2many('location.contrat', 'vehicule', string="Historique",
                                             )
    total_montant = fields.Float(string='Montant Total', compute='_compute_total_montant', store=True)

    @api.depends('vehicle_contract_ids.montant_total')
    def _compute_total_montant(self):
        for record in self:
            record.total_montant = sum(contract.montant_total for contract in record.vehicle_contract_ids)

    vehicle_maintenance_ids = fields.One2many('location.maintenance', 'vehicle_id', string="Historique",
                                             )
    maintenance_montant = fields.Float(string='Montant Total', compute='_compute_maintenance_montant', store=True)
    date_event = fields.Date(string="Event Date", compute='_compute_date_event', store=True)
    closest_date_name = fields.Char(string="Closest Date Name", compute='_compute_date_event', store=True)
    closest_date_prix = fields.Float(string="Price", compute='_compute_date_event', store=True)

    @api.depends('vehicle_maintenance_ids.cost')
    def _compute_maintenance_montant(self):
        for record in self:
            record.maintenance_montant = sum(maintenance.cost for maintenance in record.vehicle_maintenance_ids)

    @api.depends('assurance_date_fin', 'vignette_date_fin', 'visite_technique_date_fin')
    def _compute_etat_actuelle(self):
        for record in self:
            if (record.assurance_date_fin and record.assurance_date_fin < date.today()) or \
               (record.vignette_date_fin and record.vignette_date_fin < date.today()) or \
               (record.visite_technique_date_fin and record.visite_technique_date_fin < date.today()):
                record.etat_actuelle = 'bloquée'
            elif record.etat_actuelle not in ['reserve', 'en_panne', 'en_maintenance', 'sortie']:
                # Only reset to 'libre' if it's not 'reserve', 'en_panne', or 'en_maintenance'
                record.etat_actuelle = 'libre'

    @api.onchange('assurance_date_fin', 'vignette_date_fin', 'visite_technique_date_fin')
    def _onchange_date_fin(self):
        self._compute_etat_actuelle()

    def open_form_view1(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'location.contrat',
            'view_mode': 'form',
            'view_id': self.env.ref('location_test.view_contrat_form').id,
            'target': 'new',  # Opens the form view in a modal window
            'context': {'default_vehicule': self.id},  # Pre-fill the vehicle field
        }

    def action_open_maintenance_form(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'location.maintenance',
            'view_mode': 'form',
            'context': {
                'default_vehicle_id': self.id,
            },
            'target': 'new',
        }

    def read(self, fields=None, load='_classic_read'):
        res = super(vehicule, self).read(fields, load)
        for record in self:
            record._compute_etat_actuelle()
        return res

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        records = super(vehicule, self).search(args, offset, limit, order, count)
        for record in records:
            record._compute_etat_actuelle()
        return records

    def set_vehicle_to_fault(self):
        today = date.today()
        for record in self:
            # Check if there are any contracts after today's date
            future_contracts = self.env['location.contrat'].search([
                ('vehicule', '=', record.serie),
                ('date_debut', '>', today)
            ])

            if future_contracts:
                raise ValidationError(
                    "Le véhicule ne peut pas être mis en panne tant qu'il a des réservations futures. Veuillez supprimer ou modifier les réservations.")

            # If no future contracts exist, set the vehicle to 'en_panne'
            record.write({'etat_actuelle': 'en_panne'})

    def set_vehicle_to_service(self):
        for record in self:
            record.write({'etat_actuelle': 'libre'})

    @api.depends('assurance_date_fin', 'vignette_date_fin', 'visite_technique_date_fin')
    def _compute_date_event(self):
        today = date.today()
        for record in self:
            dates = {
                'assurance_date_fin': record.assurance_date_fin,
                'vignette_date_fin': record.vignette_date_fin,
                'visite_technique_date_fin': record.visite_technique_date_fin
            }
            price_fields = {
                'assurance_date_fin': record.assurance_prix,
                'vignette_date_fin': record.vignette_prix,
                'visite_technique_date_fin': record.visite_technique_prix
            }

            # Filter past dates
            future_dates = {k: v for k, v in dates.items() if v and v >= today}
            if not future_dates:
                # If all dates are past, choose the closest past date
                future_dates = {k: v for k, v in dates.items() if v}
            if future_dates:
                closest_date_field = min(future_dates, key=future_dates.get)
                record.date_event = future_dates[closest_date_field]
                record.closest_date_name = closest_date_field.replace('_fin', '').replace('_', ' ').capitalize()
                record.closest_date_prix = price_fields[closest_date_field]
            else:
                record.date_event = False
                record.closest_date_name = ''
                record.closest_date_prix = 0.0

class Constructeur(models.Model):
    _name = 'constructeur'
    _description = 'Constructeur'

    name = fields.Char(string="Constructeur", required=True)
