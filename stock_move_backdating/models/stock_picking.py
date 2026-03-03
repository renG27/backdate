# Copyright 2022 OpenSynergy Indonesia
# Copyright 2022 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

class StockPicking(models.Model):
    _inherit = "stock.picking"

    date_backdating = fields.Datetime(
        string="Actual Movement Date",
        inverse="_inverse_set_move_lines_date_backdating",
        store=True,
        # readonly=True,
        # states={
        #     "draft": [("readonly", False)],
        #     "waiting": [("readonly", False)],
        #     "confirmed": [("readonly", False)],
        #     "assigned": [("readonly", False)],
        # },
    )

    def action_update_date_done(self):
        """
        Memaksa update date_done berdasarkan date_backdating
        meskipun picking sudah Done.
        """
        for picking in self:
            if picking.date_backdating:
                # Kita langsung write ke date_done
                picking.write({
                    'date_done': picking.date_backdating
                })
                
                # Opsional: Log ke chatter agar ketahuan ada perubahan manual
                picking.message_post(body=f"Manual update: Effective Date changed to {picking.date_backdating}")

    def _inverse_set_move_lines_date_backdating(self):
        """
        Copies the date from the header to all move lines.
        """
        for picking in self:
            if hasattr(picking, 'move_lines') and picking.move_lines:
                picking.move_lines.write({"date_backdating": picking.date_backdating})

    def _action_done(self):
        """
        Ensures the 'date_done' is also updated on validation.
        """
        res = super()._action_done()
        for picking in self:
            if picking.date_backdating:
                picking.date_done = picking.date_backdating
        return res

    def _create_backorder(self):
        """
        This is the new method.
        It creates the backorder and then clears the backdating field.
        """
        backorders = super()._create_backorder()
        if backorders:
            backorders.write({"date_backdating": False})
        return backorders