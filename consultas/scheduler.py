"""Agendamento interno dos lembretes de retorno da AVA Curativos.

Em produção, mantenha apenas uma instância web e um worker Gunicorn para
evitar que processos independentes iniciem agendadores duplicados.
"""

import logging
import os
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone

logger = logging.getLogger(__name__)

_scheduler = None


def processar_lembretes():
    """Executa o comando já responsável pelas regras e controle de duplicidade."""
    logger.warning("INICIO: processamento agendado de lembretes de retorno.")
    try:
        call_command("enviar_lembretes_retorno")
        logger.warning("FIM: processamento agendado de lembretes de retorno concluído.")
    except Exception:
        logger.exception("ERRO: falha ao executar os lembretes de retorno.")


def iniciar_agendador():
    """Inicia uma única instância do APScheduler neste processo."""
    global _scheduler

    habilitado = os.environ.get("ENABLE_EMAIL_SCHEDULER", "True").lower()
    if habilitado not in ("1", "true", "yes", "on"):
        logger.info("Agendador de e-mails desabilitado por configuração.")
        return

    if _scheduler and _scheduler.running:
        return

    # O Render deve operar com uma única instância web/worker para este
    # agendador em memória. Não habilitar múltiplos workers sem lock distribuído.
    _scheduler = BackgroundScheduler(
        timezone=timezone.get_current_timezone(),
        daemon=True,
    )
    # Execução extraordinária de validação em 11/12/2026 às 10h10 (Brasília).
    # Remover este agendamento temporário após o teste.
    teste_automatico = timezone.make_aware(
        datetime(2026, 12, 11, 10, 10),
        timezone.get_current_timezone(),
    )
    _scheduler.add_job(
        processar_lembretes,
        trigger="date",
        run_date=teste_automatico,
        id="teste_automatico_20261211_1010",
        replace_existing=True,
        misfire_grace_time=60,
    )
    _scheduler.add_job(
        processar_lembretes,
        trigger="cron",
        hour="9,21",
        minute=0,
        id="lembretes_retorno_ava",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60 * 60,
    )
    _scheduler.start()
    logger.warning(
        "AGENDADOR ATIVO: lembretes programados diariamente às 09h e 21h (%s).",
        timezone.get_current_timezone_name(),
    )
