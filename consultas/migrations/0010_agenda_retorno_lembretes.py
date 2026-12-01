# Generated for agenda de retornos e notificações por e-mail.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("consultas", "0009_autosave"),
    ]

    operations = [
        migrations.AddField(
            model_name="agendaconsulta",
            name="consulta_origem",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="retornos_agendados", to="consultas.consulta"
            ),
        ),
        migrations.AddField(
            model_name="agendaconsulta",
            name="tipo_ferida",
            field=models.CharField(blank=True, default="", max_length=180),
        ),
        migrations.AddField(
            model_name="agendaconsulta",
            name="email_profissional",
            field=models.EmailField(blank=True, default="", max_length=254),
        ),
        migrations.AddField(
            model_name="agendaconsulta",
            name="lembrete_vespera_enviado",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="agendaconsulta",
            name="lembrete_dia_enviado",
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name="agendaconsulta",
            constraint=models.UniqueConstraint(
                condition=~models.Q(status="CANCELADA"),
                fields=("data", "hora"),
                name="uniq_agenda_data_hora_ativa",
            ),
        ),
    ]
