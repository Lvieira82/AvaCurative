from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0013_alter_agendaconsulta_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="retornoconsulta",
            name="lembretes_suspensos",
            field=models.BooleanField(
                default=False,
                verbose_name="Lembretes desta consulta suspensos",
            ),
        ),
    ]
