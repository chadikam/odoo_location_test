from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import date, timedelta, datetime
from odoo.exceptions import ValidationError, UserError


class Contrat(models.Model):
    _name = "location.contrat"
    _description = "Contrat de Location"
    _rec_name = "client_id"

    contract_serial = fields.Char(required=True, copy=False, readonly=True,default=lambda self: _('Nouveau Contrat'))
    vehicule = fields.Many2one(
        'location.vehicle',
        domain="[('etat_actuelle', 'in', ['libre', 'reserve', 'en_maintenance', 'sortie'])]",
        string='Véhicule',
        required=True,
        help='Véhicule loué',
        store=True,
        tracking=True
    )
    client_id = fields.Many2one('location.client', string='Client', required=True, help='Client')
    deuxieme_chauffeur = fields.Char('Deuxième chauffeur', help='Nom du deuxième chauffeur')
    date_debut = fields.Date('Date de début', required=True, help='Date de début de la location', default=date.today())
    date_fin = fields.Date('Date de fin', required=True, help='Date de fin de la location', default=date.today())
    nombre_jour = fields.Integer('Nombre de jours', compute='_compute_nombre_jour', store=True, readonly=True,tracking=True)
    prix_par_jour = fields.Float(store=True, help='prix par jour', readonly=True,tracking=True)
    cautionnement = fields.Float('Cautionnement', help='Montant du cautionnement', default='500')
    etat_cautionnement = fields.Selection([
        ('rendement_totale', 'Totallement rendu'),
        ('rendement_partielle', 'Partiellement rendu')
    ], string="Cautionnement", default='rendement_totale', store=True, required=True)
    montant_non_rendu = fields.Float(string='Montant Non Rendu', store=True)
    montant_rendu = fields.Float(string='Montant Rendu', compute='_compute_montant_rendu', store=True, readonly=True)
    cause = fields.Text(string='Cause')

    @api.depends('montant_non_rendu')
    def _compute_montant_rendu(self):
        for record in self:
            record.montant_rendu = record.cautionnement - record.montant_non_rendu if record.cautionnement else 0

    @api.depends('date_debut', 'date_fin')
    def _compute_nombre_jour(self):
        for record in self:
            if record.date_debut and record.date_fin:
                delta = record.date_fin - record.date_debut
                record.nombre_jour = delta.days + 1  # Include the start date
            else:
                record.nombre_jour = 0


    @api.onchange('vehicule')
    def _onchange_vehicule(self):
        if self.vehicule:
            self.prix_par_jour = self.vehicule.montant_par_jour

    @api.depends('prix_par_jour', 'nombre_jour', 'montant_non_rendu')
    def _compute_montant_total(self):
        for record in self:
            record.montant_total = record.prix_par_jour * record.nombre_jour + record.montant_non_rendu

    @api.model
    def create(self, vals):
        # Check if the contract serial number needs to be generated
        if vals.get('contract_serial', _('Nouveau Contrat')) == _('Nouveau Contrat'):
            vals['contract_serial'] = self.env['ir.sequence'].next_by_code('contract.sequence') or _('Nouveau Contrat')

        if 'vehicule' in vals:
            vehicle = self.env['location.vehicle'].browse(vals['vehicule'])
            if vehicle:
                # Set prix_par_jour from the vehicle
                vals['prix_par_jour'] = vehicle.montant_par_jour

                # Check for availability and prevent past dates
                start_date = fields.Date.from_string(vals.get('date_debut'))
                end_date = fields.Date.from_string(vals.get('date_fin'))

                if start_date < date.today() or end_date < start_date:
                    raise UserError(_('You cannot select dates in the past or the end date before the start date.'))

                self._check_vehicle_availability(vehicle, start_date, end_date)

                # Reserve the vehicle if the start date is today or in the future
                if start_date <= date.today():
                    vehicle.write({'etat_actuelle': 'reserve'})

        res = super(Contrat, self).create(vals)

        # Schedule jobs to update the vehicle status
        if 'kilometrage_after' in vals and res.vehicule:
            if vals['kilometrage_after'] > 0:
                res.vehicule.write({'kilometrage': vals['kilometrage_after']})

        # Schedule vehicle status update jobs
        self._schedule_vehicle_status_update(res)
        self._schedule_contract_status_update(res)

        return res

    def write(self, vals):
        # Call super method first
        res = super(Contrat, self).write(vals)

        # Check for availability before updating the record
        if 'vehicule' in vals or 'date_debut' in vals or 'date_fin' in vals:
            vehicle = self.vehicule
            if vehicle:
                # Only check for overlapping if the vehicle is changing or dates are updated
                self._check_vehicle_availability(
                    vehicle,
                    fields.Date.from_string(vals.get('date_debut', self.date_debut)),
                    fields.Date.from_string(vals.get('date_fin', self.date_fin))
                )
                # Update vehicle status based on dates
                date_debut = fields.Date.from_string(vals.get('date_debut', self.date_debut))
                if date_debut <= date.today():
                    vehicle.write({'etat_actuelle': 'reserve'})
                if 'date_fin' in vals and fields.Date.from_string(vals.get('date_fin')) > date.today():
                    vehicle.write({'etat_actuelle': 'libre'})

        # Update the kilometrage in the vehicle if kilometrage_after is greater than 0
        if 'kilometrage_after' in vals and self.vehicule:
            if vals['kilometrage_after'] > 0:
                self.vehicule.write({'kilometrage': vals['kilometrage_after']})
        return res

    def _schedule_vehicle_status_update(self, record):
        if record.date_debut:
            self.env['ir.cron'].create({
                'name': 'Update Vehicle Status to Reserved',
                'model_id': self.env.ref('location_test.model_location_contrat').id,
                'state': 'code',
                'code': f"model._update_vehicle_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_debut),
            })
        if record.date_fin:
            self.env['ir.cron'].create({
                'name': 'Update Vehicle Status to Available',
                'model_id': self.env.ref('location_test.model_location_contrat').id,
                'state': 'code',
                'code': f"model._reset_vehicle_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_fin + timedelta(days=1)),
            })

    def _update_vehicle_status(self, contract_id):
        contract = self.browse(contract_id)
        if contract.date_debut and date.today() >= fields.Date.from_string(contract.date_debut):
            contract.vehicule.write({'etat_actuelle': 'reserve'})

    def _reset_vehicle_status(self, contract_id):
        contract = self.browse(contract_id)
        if contract.date_fin and date.today() > fields.Date.from_string(contract.date_fin):
            contract.vehicule.write({'etat_actuelle': 'libre'})

        # New selection field for status
    contract_status = fields.Selection([
        ('B', 'Future'),
        ('A', 'Actuel'),
        ('C', 'Rangé'),
    ], string='Status', compute='_compute_contract_status', store=True)

    @api.depends('date_debut', 'date_fin')
    def _compute_contract_status(self):
        today = date.today()
        for record in self:
            if record.date_debut > today:
                record.contract_status = 'B'
            elif record.date_fin < today:
                record.contract_status = 'C'
            else:
                record.contract_status = 'A'
    def _schedule_contract_status_update(self, record):
        if record.date_debut:
            self.env['ir.cron'].create({
                'name': 'Update contract Status to Actuel',
                'model_id': self.env.ref('location_test.model_location_contrat').id,
                'state': 'code',
                'code': f"model._update_contract_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_debut),
            })
        if record.date_fin:
            self.env['ir.cron'].create({
                'name': 'Update contract Status to Range',
                'model_id': self.env.ref('location_test.model_location_contrat').id,
                'state': 'code',
                'code': f"model._reset_contract_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_fin + timedelta(days=1)),
            })

    def _update_contract_status(self, contract_id):
        contract = self.browse(contract_id)
        if contract.date_debut and date.today() >= fields.Date.from_string(contract.date_debut):
            contract.contract_status = 'A'

    def _reset_contract_status(self, contract_id):
        contract = self.browse(contract_id)
        if contract.date_fin and date.today() > fields.Date.from_string(contract.date_fin):
            contract.contract_status = 'C'

    def _check_vehicle_availability(self, vehicle, start_date, end_date):
        overlapping_contracts = self.env['location.contrat'].search([
            ('vehicule', '=', vehicle.id),
            ('date_debut', '<', end_date),
            ('date_fin', '>', start_date),
            ('id', '!=', self.id)  # Exclude the current record
        ])
        if overlapping_contracts:
            raise UserError(_('The selected vehicle is already reserved for the specified period.'))

    def open_payment_details(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'encaissement',
            'view_mode': 'form',
            'view_id': self.env.ref('location_test.view_encaissement_form').id,
            'target': 'new',  # Opens the form view in a modal window
            'context': {'default_contrat_id': self.id},  # Pre-fill the vehicle field

        }

    payment_ids = fields.One2many('encaissement', 'contrat_id', string="Details payment")
    total_filtered_payments = fields.Float(string="Montant Payé", compute='_compute_total_filtered_payments')
    total_bank_payments = fields.Float(string="Montant En Attent", compute='_compute_total_bank_payments')
    montant_total = fields.Float('Montant total', compute='_compute_montant_total', store=True, readonly=True, help='Montant total de la location', tracking=True)

    montant_restant = fields.Float(string="Montant Restant", compute='_compute_montant_restant')

    @api.depends('total_filtered_payments', 'total_bank_payments', 'montant_total')
    def _compute_montant_restant(self):
        for contract in self:
            contract.montant_restant = contract.montant_total - (contract.total_filtered_payments + contract.total_bank_payments)

    @api.depends('payment_ids')
    def _compute_total_filtered_payments(self):
        for contract in self:
            total = 0.0
            for payment in contract.payment_ids:
                if payment.type_encaissement == 'espece':
                    total += payment.montant_espece
                elif payment.type_encaissement == 'virement' and payment.montant_details_virement == 'paye':
                    total += payment.montant_virement
                elif payment.type_encaissement == 'cheque' and payment.status_cheque == 'paye':
                    total += payment.montant_cheque
            contract.total_filtered_payments = total

    @api.depends('payment_ids')
    def _compute_total_bank_payments(self):
        for contract in self:
            total = 0.0
            for payment in contract.payment_ids:
                # Check if montant_details_virement or status_cheque match the conditions
                if payment.type_encaissement == 'virement':
                    if payment.montant_details_virement in ['en_banque', 'en_attente']:
                        total += payment.montant_virement
                elif payment.type_encaissement == 'cheque':
                    if payment.status_cheque in ['en_banque', 'en_attente']:
                        total += payment.montant_cheque

            # Ensure total_bank_payments is always assigned
            contract.total_bank_payments = total

    @api.depends('vehicule')
    def _compute_kilometrage(self):
        for record in self:
            if record.vehicule:
                record.kilometrage = record.vehicule.kilometrage
            else:
                record.kilometrage = 0  # Or whatever default value you want

    def action_prendre_voiture(self):
        # Update the vehicle status to 'Sortie'
        for record in self:
            if record.vehicule:
                record.vehicule.write({'etat_actuelle': 'sortie'})

        # Open the checklist form view
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'location.checklist',
            'view_mode': 'form',
            'view_id': self.env.ref('location_test.view_vehicle_checklist_form').id,
            'target': 'new',  # Opens the form view in a modal window
            'context': {'default_contrat_id': self.id},  # Pre-fill the contract field in the checklist
        }

    def action_rendre_voiture(self):
        for record in self:
            # Change the vehicle status to 'Libre'
            if record.vehicule:
                record.vehicule.write({'etat_actuelle': 'libre'})

            # Find the checklist associated with this contract
            checklist = self.env['location.checklist'].search([('contrat_id', '=', record.id)], limit=1)

            if checklist:
                # Open the checklist form view
                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'location.checklist',
                    'view_mode': 'form',
                    'res_id': checklist.id,  # Open the specific checklist record
                    'target': 'new',  # Open in the current window
                }

    vehicule_etat_actuelle = fields.Selection(related='vehicule.etat_actuelle', string="État Actuelle du Véhicule", store=True, readonly=True)

    def unlink(self):
        for record in self:
            if record.contract_status == 'C':  # 'C' corresponds to 'Rangé'
                raise UserError(_('You cannot delete a contract with the status "Rangé".'))
        return super(Contrat, self).unlink()