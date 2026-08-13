from odoo import models, fields, api


class testing(models.Model):
    _name="testing.billofmaterial"
    _description="testing "
    
    
    name=fields.Char(string="name")
    fname=fields.Char(string="fname")
    
    