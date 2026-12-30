
# -*- coding: utf-8 -*-

from odoo import http, SUPERUSER_ID
from odoo.addons.web.controllers.home import Home as WebHome
from odoo.addons.web.controllers.session import Session
from odoo.http import request
from datetime import datetime


class UserLogin(WebHome):

    @http.route()
    def web_login(self, redirect=None, **kw):

        response = super(UserLogin, self).web_login(
            redirect=redirect, **kw
        )

        # Process only successful authenticated logins
        if request.params.get('login_success') and request.session.uid:

            uid = request.session.uid

            user = (
                request.env['res.users']
                .with_user(SUPERUSER_ID)
                .browse(uid)
                .exists()
            )

            if user:
                user.write({'status': 'done'})

                config_params = (
                    request.env['ir.config_parameter']
                    .sudo()
                )

                need_to_store = config_params.get_param(
                    'hia_user_login_status.store_user_time'
                )

                if str(need_to_store).lower() in ('true', '1', 'yes'):

                    request.env['res.users.logger'].sudo().create({
                        'username': user.id,
                        'login_time': datetime.now(),
                    })

        return response


class UserSession(Session):

    @http.route()
    def logout(self, redirect='/web'):

        # Capture UID before the original logout clears the session
        uid = request.session.uid

        if uid:

            user = (
                request.env['res.users']
                .with_user(SUPERUSER_ID)
                .browse(uid)
                .exists()
            )

            if user:

                user.write({'status': 'blocked'})

                config_params = (
                    request.env['ir.config_parameter']
                    .sudo()
                )

                need_to_store = config_params.get_param(
                    'hia_user_login_status.store_user_time'
                )

                if str(need_to_store).lower() in ('true', '1', 'yes'):

                    # Close the latest open login record for this user
                    record = (
                        request.env['res.users.logger']
                        .sudo()
                        .search(
                            [
                                ('username', '=', user.id),
                                ('logout_time', '=', False),
                            ],
                            order='login_time desc, id desc',
                            limit=1,
                        )
                    )

                    if record:
                        record.write({
                            'logout_time': datetime.now(),
                        })

        return super(UserSession, self).logout(redirect=redirect)
