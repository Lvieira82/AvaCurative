import os

from django.apps import AppConfig


class ConsultasConfig(AppConfig):
    name = "consultas"

    def ready(self):
        # O reloader do runserver cria dois processos; somente o processo
        # principal deve iniciar o agendador.
        if os.environ.get("RUN_MAIN") == "true" or not os.environ.get("RUN_MAIN"):
            from .scheduler import iniciar_agendador

            iniciar_agendador()
