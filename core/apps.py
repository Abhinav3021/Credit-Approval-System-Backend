
from django.apps import AppConfig

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # We are no longer scheduling tasks directly in ready()
        # Tasks will be triggered via a custom management command after migrations.
        pass