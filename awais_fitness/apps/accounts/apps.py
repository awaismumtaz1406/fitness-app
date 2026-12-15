from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "apps.accounts"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in

        # No SQL auth_user table.
        user_logged_in.disconnect(dispatch_uid="update_last_login")
