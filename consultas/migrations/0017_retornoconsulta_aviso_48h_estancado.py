from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0016_retornoconsulta_lembretes_suspensos"),
    ]

    operations = [
        migrations.AddField(
            model_name="retornoconsulta",
            name="aviso_48h_estancado",
            field=models.BooleanField(
                default=False,
                verbose_name="Aviso informativo de 48h estancado",
            ),
        ),
    ]
