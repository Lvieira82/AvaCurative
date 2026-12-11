import os
import sys

from django.apps import AppConfig


class ConsultasConfig(AppConfig):
    name = "consultas"

    def ready(self):
        # Evita iniciar o agendador em comandos como migrate, shell e test.
        # No runserver, inicia somente no processo filho do autoreloader.
        argumentos = " ".join(sys.argv).lower()
        executando_runserver = "runserver" in argumentos
        executando_gunicorn = "gunicorn" in argumentos

        if executando_runserver and os.environ.get("RUN_MAIN") != "true":
            return

        if not (executando_runserver or executando_gunicorn):
            return

        from .scheduler import iniciar_agendador

        iniciar_agendador()
