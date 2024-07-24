from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date, timedelta

class LocationMaintenance(models.Model):
    _name = 'location.maintenance'
    _description = 'Maintenance Records'
    _inherit = ['mail.thread']
    _rec_name = 'maintenance_reference'

    # Existing Fields
    maintenance_reference = fields.Char(string="Reference", required=True, copy=False, readonly=True,
                                        default=lambda self: _('New'))
    vehicle_id = fields.Many2one('location.vehicle', string='Vehicule', required=True,
                                 help='Vehicle under maintenance', store=True, tracking=True)
    date_debut1 = fields.Date('Date de début', required=True, help='Date de début de la location', default=date.today())
    date_fin1 = fields.Date('Date de fin', required=True, help='Date de fin de la location', default=date.today())
    maintenance_type = fields.Selection([
        ('preventive', 'Preventive'),
        ('corrective', 'Corrective'),
        ('predictive', 'Predictive'),
    ], string="Type Maintenance", required=True, default='preventive', help='Type of maintenance')
    maintenance_responsibility = fields.Many2one('res.users', string='Responsable', default=lambda self: self.env.user)
    description = fields.Text(string='Description', help='Description of the maintenance')
    cost = fields.Float(string='Coût', required=True, help='Cost of the maintenance')
    status = fields.Selection([
        ('scheduled', 'Planifié'),
        ('in_progress', 'En Cours'),
        ('sortie', 'Sortie'),
        ('completed', 'Terminé'),
        ('annuller', 'Annulé'),
    ], string="Statut", required=True, default='scheduled', help='Status of the maintenance', tracking=True, compute='_compute_status', store=True)
    parts_replaced = fields.Text(string='Pièces Remplacées',
                                 help='List of parts that were replaced during maintenance')
    # New Fields
    fournisseur_id = fields.Many2one('location.fournisseur', string="fournisseur", help='Supplier for the maintenance')
    service_ids = fields.Many2many('service', string="Services", help='Services provided by the supplier')
    additional_costs = fields.Float(
        string='Coûts supplémentaires',
        help='Examples of additional costs: taxi, parking fees, etc.'
    )

    @api.onchange('fournisseur_id')
    def _onchange_fournisseur_id(self):
        if self.fournisseur_id:
            self.service_ids = self.fournisseur_id.service_id
        else:
            self.service_ids = False

    @api.model
    def create(self, vals):
        if vals.get('maintenance_reference', _('New')) == _('New'):
            vals['maintenance_reference'] = self.env['ir.sequence'].next_by_code('maintenance.sequence') or _('New')
        maintenance = super(LocationMaintenance, self).create(vals)
        maintenance._update_vehicle_status()
        self._schedule_maintenance_status_update(maintenance)
        return maintenance

    def write(self, vals):
        res = super(LocationMaintenance, self).write(vals)
        self._update_vehicle_status()
        return res

    @api.constrains('date_debut1', 'date_fin1', 'vehicle_id')
    def _check_vehicle_availability(self):
        for record in self:
            overlapping_contracts = self.env['location.contrat'].search([
                ('vehicule', '=', record.vehicle_id.id),
                ('date_debut', '<', record.date_fin1),
                ('date_fin', '>', record.date_debut1)
            ])
            if overlapping_contracts:
                raise ValidationError("Le véhicule sélectionné a des contrats qui se chevauchent pendant la période de maintenance. Veuillez soit modifier les dates, soit supprimer les contrats.")

    @api.depends('date_debut1', 'date_fin1', 'status')
    def _compute_status(self):
        today = date.today()
        for record in self:
            if record.status == 'annuller':
                continue  # Keep the status as 'annuler'

            if record.date_debut1 and record.date_fin1:
                if today < record.date_debut1:
                    record.status = 'scheduled'
                elif record.date_debut1 <= today <= record.date_fin1:
                    record.status = 'in_progress'
                elif today > record.date_fin1:
                    record.status = 'completed'

    @api.model
    def _cron_update_maintenance_status(self):
        records = self.search([('status', '!=', 'completed')])
        for record in records:
            record._compute_status()

    def _update_vehicle_status(self):
        today = date.today()
        for record in self:
            vehicle = record.vehicle_id

            # Check if the maintenance status is 'annuller'
            if record.status == 'annuller':
                # Search for any ongoing contracts for the vehicle on the current date
                ongoing_contracts = self.env['location.contrat'].search([
                    ('vehicule', '=', vehicle.id),
                    ('date_debut', '<=', today),
                    ('date_fin', '>=', today)
                ])

                # If there are ongoing contracts, set the vehicle status to 'reserve'
                if ongoing_contracts:
                    vehicle.etat_actuelle = 'reserve'
                else:
                    # Otherwise, set the vehicle status to 'libre'
                    vehicle.etat_actuelle = 'libre'

            else:
                # Set the vehicle status based on the maintenance status
                if record.status == 'sortie':
                    vehicle.etat_actuelle = 'en_maintenance'
                else:
                    # Check if there are ongoing contracts
                    ongoing_contracts = self.env['location.contrat'].search([
                        ('vehicule', '=', vehicle.id),
                        ('date_debut', '<=', today),
                        ('date_fin', '>=', today)
                    ])

                    # If there are ongoing contracts, set the vehicle status to 'reserve'
                    if ongoing_contracts:
                        vehicle.etat_actuelle = 'reserve'
                    else:
                        # Otherwise, set the vehicle status to 'libre'
                        vehicle.etat_actuelle = 'libre'

    def set_status_annulle(self):
        self.status = 'annuller'
        self.cost = 0.0

    def action_prendre_en_maintenance(self):
        self.status = 'sortie'

    def action_rendre_en_maintenance(self):
        self.status = 'completed'

    @api.model
    def save_and_close(self, vals):
        """Save the appointment with provided values and close the form."""
        # Your save logic here
        self.write(vals)
        return {'type': 'ir.actions.act_window_close'}

# New computed field to check if any changes have been made
    has_changes = fields.Boolean(compute='_compute_has_changes', store=True)

    @api.depends('vehicle_id', 'date_debut1', 'date_fin1', 'maintenance_type', 'description', 'cost', 'status', 'parts_replaced', 'fournisseur_id', 'service_ids')
    def _compute_has_changes(self):
        for record in self:
            # Compare the current values with the original values to determine if there have been changes
            has_changes = any(record[field] != record._origin[field] for field in [
                'vehicle_id', 'date_debut1', 'date_fin1', 'maintenance_type', 'description', 'cost', 'status', 'parts_replaced', 'fournisseur_id', 'service_ids'])
            record.has_changes = has_changes

    def _schedule_maintenance_status_update(self, record):
        if record.date_debut1:
            self.env['ir.cron'].create({
                'name': 'Update Maintenance Status to sortie',
                'model_id': self.env.ref('location_test.model_location_maintenance').id,
                'state': 'code',
                'code': f"model._update_maintenance_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_debut1),
            })
        if record.date_fin1:
            self.env['ir.cron'].create({
                'name': 'Update Maintenance Status to completed',
                'model_id': self.env.ref('location_test.model_location_maintenance').id,
                'state': 'code',
                'code': f"model._reset_maintenance_status({record.id})",
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': 1,
                'doall': False,
                'nextcall': fields.Date.to_string(record.date_fin1 + timedelta(days=1)),
            })

    def _update_maintenance_status(self, maintenance_id):
        maintenance = self.browse(maintenance_id)
        # Only update status if it's not 'annulle'
        if maintenance.status != 'annuller' and maintenance.date_debut1 and date.today() >= maintenance.date_debut1:
            maintenance.status = 'in_progress'

    def _reset_maintenance_status(self, maintenance_id):
        maintenance = self.browse(maintenance_id)
        # Only update status if it's not 'annulle'
        if maintenance.status != 'annuller' and maintenance.date_fin1 and date.today() > maintenance.date_fin1:
            maintenance.status = 'completed'
