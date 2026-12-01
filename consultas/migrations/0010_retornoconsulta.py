from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0009_autosave"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RetornoConsulta",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("data_retorno", models.DateField(blank=True, null=True)),
                ("retorno_agendado", models.BooleanField(default=False)),
                ("registrado_em", models.DateTimeField(auto_now_add=True)),
                ("email_48h_enviado_em", models.DateTimeField(blank=True, null=True)),
                ("email_vespera_enviado_em", models.DateTimeField(blank=True, null=True)),
                ("email_dia_enviado_em", models.DateTimeField(blank=True, null=True)),
                ("consulta", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="retorno", to="consultas.consulta")),
                ("profissional", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="retornos_consulta", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-registrado_em"]},
        ),
    ]
