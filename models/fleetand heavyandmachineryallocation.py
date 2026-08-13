from odoo import models, fields, api


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    machinery_type = fields.Selection([
        ('commercial', 'Standard Vehicle'),
        ('heavy', 'Heavy Industrial Machinery')
    ], default='commercial', string='Asset Classification')
    
    ownership_type = fields.Selection([
        ('owned', 'Company Owned Asset'),
        ('rented', 'Third-Party Rental Equipment')
    ], default='owned', string='Ownership Status', required=True)
    
    vendor_id = fields.Many2one('res.partner', string='Rental Supplier', help="Vendor providing this rented machinery")
    hourly_cost = fields.Float(string='Internal/Rental Cost per Hour', help="Cost charged to projects per operating hour")
    
    
    
class MachineryAllocation(models.Model):
    _name = 'machinery.allocation'
    _description = 'Machinery Project Allocation'
    _inherit = ['mail.thread']

    vehicle_id = fields.Many2one('fleet.vehicle', string='Machinery/Equipment', required=True, domain=[('machinery_type', '=', 'heavy')])
    project_id = fields.Many2one('project.project', string='Target Construction Site', required=True)
    start_date = fields.Datetime(string='Allocation Start', required=True)
    end_date = fields.Datetime(string='Allocation End', required=True)
    state = fields.Selection([
        ('draft', 'Draft Scheduled'),
        ('active', 'Deployed On-Site'),
        ('returned', 'Returned to Yard')
    ], default='draft', tracking=True)

    initial_hour_meter = fields.Float(string='Starting Hour Counter')
    closing_hour_meter = fields.Float(string='Ending Hour Counter')
    total_hours_used = fields.Float(string='Total Project Hours', compute='_compute_hours_used', store=True)
    @api.depends('initial_hour_meter', 'closing_hour_meter')
    def _compute_hours_used(self):
        for alloc in self:
            if alloc.closing_hour_meter >= alloc.initial_hour_meter:
                alloc.total_hours_used = alloc.closing_hour_meter - alloc.initial_hour_meter
            else:
                alloc.total_hours_used = 0.0

    @api.constrains('start_date', 'end_date', 'vehicle_id')
    def _check_double_booking(self):
        for record in self:
            overlap = self.env['machinery.allocation'].search([
                ('id', '!=', record.id),
                ('vehicle_id', '=', record.vehicle_id.id),
                ('state', '=', 'active'),
                ('start_date', '<', record.end_date),
                ('end_date', '>', record.start_date)
            ])
            if overlap:
                raise ValidationError(f"Equipment {record.vehicle_id.name} is already deployed to another construction site during this time framework!")