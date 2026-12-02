from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("consultas", "0011_suspensaoavisopaciente"),
    ]

    operations = [
        migrations.AddField(
            model_name="retornoconsulta",
            name="observacoes_email",
            field=models.TextField(
                blank=True,
                default="",
                verbose_name="Observações para este atendimento",
            ),
        ),
    ]
