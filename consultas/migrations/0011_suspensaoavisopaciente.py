from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("consultas", "0010_retornoconsulta"),
        ("pacientes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SuspensaoAvisoPaciente",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("suspenso_em", models.DateTimeField(auto_now_add=True)),
                ("ativo", models.BooleanField(default=True)),
                ("paciente", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="suspensoes_avisos", to="pacientes.paciente")),
                ("profissional", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="suspensoes_avisos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Suspensão de aviso por paciente",
                "unique_together": {("profissional", "paciente")},
            },
        ),
    ]
