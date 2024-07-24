from odoo import models, fields, api

class LocationFournisseur(models.Model):
    _name = 'location.fournisseur'
    _description = 'Supplier'
    _rec_name = "client_fournisseur"


    client_fournisseur = fields.Char(string="fournisseur")
    adresse = fields.Char(string="Address")
    telephone = fields.Char(string="Numéro de téléphone")
    service_id = fields.Many2many('service', string="Services", required=True, ondelete='restrict')
    image = fields.Image(string="Image")

# New computed field to check if any changes have been made
    has_changes = fields.Boolean(compute='_compute_has_changes', store=True)

    @api.depends('client_fournisseur', 'adresse', 'telephone', 'service_id', 'image')
    def _compute_has_changes(self):
        for record in self:
            # Compare the current values with the original values to determine if there have been changes
            has_changes = any(record[field] != record._origin[field] for field in [
                'client_fournisseur', 'adresse', 'telephone', 'service_id', 'image'])
            record.has_changes = has_changes

    @api.model
    def save_and_close(self, vals):
        """Save the appointment with provided values and close the form."""
        # Your save logic here
        self.write(vals)
        return {'type': 'ir.actions.act_window_close'}

    fournisseur_maintenance_ids = fields.One2many('location.maintenance', 'fournisseur_id', string="Historique",
                                              readonly=True)
