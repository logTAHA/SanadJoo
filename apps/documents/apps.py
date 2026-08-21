from django.apps import AppConfig

class DocumentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.documents'

    def ready(self):
        # Register model-signal receivers once Django has loaded the app.
        from . import signals  # noqa: F401
