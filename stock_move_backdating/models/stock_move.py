# Copyright 2015-2016 Agile Business Group (<http://www.agilebg.com>)
# Copyright 2015 BREMSKERL-REIBBELAGWERKE EMMERLING GmbH & Co. KG
#    Author Marco Dieckhoff
# Copyright 2022 OpenSynergy Indonesia
# Copyright 2022 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

class StockMove(models.Model):
    _inherit = "stock.move"

    date_backdating = fields.Datetime(
        string="Actual Movement Date",
    )

    @api.constrains("date_backdating")
    def _check_date_backdating(self):
        for move in self:
            if move.date_backdating and move.date_backdating > fields.Datetime.now():
                raise UserError(
                    _("You can not process an actual " "movement date in the future.")
                )

    def write(self, vals):
        """
        Override write method untuk memicu kalkulasi ulang secara manual.
        """
        res = super().write(vals)
        if 'date_backdating' in vals:
            for move in self:
                if move.picking_id:
                    # Ini adalah trigger manual untuk menggantikan @api.depends
                    move.picking_id._compute_date_backdating()
        return res

    def _update_svl_backdate(self):
        self.ensure_one()
        if not self.stock_valuation_layer_ids:
            return
        query = """
            UPDATE stock_valuation_layer
               SET create_date = %(create_date)s
             WHERE id IN %(svl_ids)s
        """
        params = {
            "create_date": self.date_backdating,
            "svl_ids": tuple(self.stock_valuation_layer_ids.ids),
        }
        self.env.cr.execute(query, params)

    def _action_done(self, cancel_backorder=False):
        res = super()._action_done(cancel_backorder=cancel_backorder)
        for move in res.filtered('date_backdating'):
            move.date = move.date_backdating
            move._update_svl_backdate()
            for svl in move.stock_valuation_layer_ids:
                if svl.account_move_id:
                    account_move = svl.account_move_id
                    if account_move.state == 'posted':
                        account_move.button_draft()
                    account_move.name = "/"
                    account_move.date = move.date_backdating
                    account_move.action_post()
        return res