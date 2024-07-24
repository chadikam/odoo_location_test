from odoo import api, fields, models, _


class Checklist(models.Model):
    _name = 'location.checklist'

    # Pre-Reservation Checklist Fields
    contrat_id = fields.Many2one('location.contrat', string='Contrat', required=True)
    vehicle_status = fields.Selection(related='contrat_id.vehicule.etat_actuelle', string='Vehicle Status', store=True, readonly=True)

    # Pre-reservation fields
    tires_condition = fields.Selection([
        ('good', 'Bonne'),
        ('average', 'Moyenne'),
        ('bad', 'Mauvaise')
    ], string='État des Pneus', required=True, default='good', help='Condition of tires at the time of reservation')

    engine_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État du Moteur', required=True, default='good', help='Condition of engine at the time of reservation')

    interior_cleanliness = fields.Selection([
        ('clean', 'Propre'),
        ('average', 'Moyenne'),
        ('dirty', 'Sale')
    ], string='Propreté de l\'Intérieur', required=True, default='clean', help='Interior cleanliness at the time of reservation')

    exterior_cleanliness = fields.Selection([
        ('clean', 'Propre'),
        ('average', 'Moyenne'),
        ('dirty', 'Sale')
    ], string='Propreté de l\'Extérieur', required=True, default='clean', help='Exterior cleanliness at the time of reservation')


    # Additional Details
    headlights_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État des Phares', required=True, default='good', help='Condition of headlights at the time of reservation')

    brake_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État des Freins', required=True, default='good', help='Condition of brakes at the time of reservation')

    oil_level = fields.Float(string='Niveau d\'Huile', required=True, help='Niveau d\'huile en pourcentage')

    windshield_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État du Pare-brise', required=True, default='good', help='Condition of windshield at the time of reservation')

    # Image fields
    front_image = fields.Binary(string='Image Avant')
    rear_image = fields.Binary(string='Image Arrière')
    left_image = fields.Binary(string='Image Gauche')
    right_image = fields.Binary(string='Image Droite')

    # Post-Reservation Checklist Fields
    post_reservation_tires_condition = fields.Selection([
        ('good', 'Bonne'),
        ('average', 'Moyenne'),
        ('bad', 'Mauvaise')
    ], string='État des Pneus', required=False, help='Condition of tires at the time of return')

    post_reservation_engine_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État du Moteur', required=False, help='Condition of engine at the time of return')

    post_reservation_interior_cleanliness = fields.Selection([
        ('clean', 'Propre'),
        ('average', 'Moyenne'),
        ('dirty', 'Sale')
    ], string='Propreté de l\'Intérieur', required=False, help='Interior cleanliness at the time of return')

    post_reservation_exterior_cleanliness = fields.Selection([
        ('clean', 'Propre'),
        ('average', 'Moyenne'),
        ('dirty', 'Sale')
    ], string='Propreté de l\'Extérieur', required=False, help='Exterior cleanliness at the time of return')

    post_reservation_headlights_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État des Phares', required=False, help='Condition of headlights at the time of return')

    post_reservation_brake_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État des Freins', required=False, help='Condition of brakes at the time of return')

    post_reservation_oil_level = fields.Float(string='Niveau d\'Huile', required=False, help='Niveau d\'huile en pourcentage à la restitution')

    post_reservation_windshield_condition = fields.Selection([
        ('good', 'Bon'),
        ('average', 'Moyen'),
        ('bad', 'Mauvais')
    ], string='État du Pare-brise', required=False, help='Condition of windshield at the time of return')

    # Post-Reservation Image fields
    post_reservation_front_image = fields.Binary(string='Image Avant')
    post_reservation_rear_image = fields.Binary(string='Image Arrière')
    post_reservation_left_image = fields.Binary(string='Image Gauche')
    post_reservation_right_image = fields.Binary(string='Image Droite')

    vehicle_id = fields.Many2one('location.vehicle', string='Vehicle', readonly=True)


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