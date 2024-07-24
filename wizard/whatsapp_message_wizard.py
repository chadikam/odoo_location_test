from odoo import models, fields, api

class WhatsappMessageWizard(models.TransientModel):
    _name = 'whatsapp.message.wizard'
    _description = "Whatsapp Message Wizard"

    user_id = fields.Many2one('location.client', string="Recipient")
    mobile = fields.Char(related='user_id.contact_number', required=True)
    message = fields.Text(string="Message", required=True)

    def send_message(self):
        if self.message and self.mobile:
            message_string = ''
            message = self.message.split(' ')
            for msg in message:
                message_string = message_string + msg + '%20'

            message_string = message_string[:(len(message_string) - 3)]
            return {
                'type': 'ir.actions.act_url',
                'url': "https://api.whatsapp.com/send?phone=" + self.mobile + "&text=" + message_string,
                'target': 'new',
                'res_id': self.id,
            }
