from odoo import models, fields, api


class BillOfQuantities(models.Model):
    _name = "construction.quantities"
    _description = "Bill of Quantities"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="BOQ Number", required=True, copy=False, readonly=True, default=lambda self: 'BOQ/New')
    project_id = fields.Many2one('project.project', string="Project", required=True)
    partner = fields.Many2one('res.partner', string='Client', related='project_id.partner_id', store=True)
    line_ids = fields.One2many('construction.boq.line', 'boq_id', string='BoQ Lines')
    version = fields.Char(string='Version', default='1.0', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('cancelled', 'Cancelled')
    ], default='draft', string='Status', tracking=True)

    # FIX 1: Move currency_id ABOVE the total_cost monetary field
    currency_id = fields.Many2one('res.currency', related='project_id.currency_id', string='Currency', store=True)
    
    # Now Odoo knows currency_id exists when compiling total_cost
    total_cost = fields.Monetary(string='Total Estimated Cost', compute='_compute_totals', store=True)

    @api.depends('line_ids.subtotal')
    def _compute_totals(self):
        for boq in self:
            boq.total_cost = sum(line.subtotal for line in boq.line_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'BOQ/New') == 'BOQ/New':
                vals['name'] = self.env['ir.sequence'].next_by_code('construction.boq') or 'BOQ/New'
        return super().create(vals_list)

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_draft(self):
        self.write({'state': 'draft'})


class ConstructionBoQLine(models.Model):
    _name = 'construction.boq.line'
    _description = "Construction BoQ Line"

    # FIX 2: Pointed to the exact, correct parent model name 'construction.quantities'
    boq_id = fields.Many2one('construction.quantities', string='BoQ Reference', ondelete='cascade')
    
    # FIX 3: Fixed spelling from 'catagorey' to 'category'
    category = fields.Selection([
        ('earthworks', 'Earthworks & Excavation'),
        ('structural', 'Concrete & Structural'),
        ('finishing', 'Finishing Works'),
        ('mep', 'Mechanical, Electrical & Plumbing')
    ], string="Work Category", required=True)

    item_name = fields.Char(string="Item Description", required=True)
    product_id = fields.Many2one("product.product", string="Material/Resource")
    quantity = fields.Float(string="Estimated Qty", default=1.0)
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure")
    unit_cost = fields.Float(string="Unit Cost")
    
    # FIX 4: Uncommented currency_id and placed it ABOVE subtotal so the line-level Monetary field works
    currency_id = fields.Many2one('res.currency', related='boq_id.currency_id', string='Currency', store=True)
    subtotal = fields.Monetary(string="Subtotal", compute='_compute_subtotal', store=True)

    @api.depends('quantity', 'unit_cost')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_cost
