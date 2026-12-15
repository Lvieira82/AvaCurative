from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pacientes", "0002_alter_paciente_origem"),
    ]

    operations = [
        migrations.AddField(
            model_name="paciente",
            name="diabetes",
            field=models.BooleanField(default=False, verbose_name="Diabetes (DM)"),
        ),
        migrations.AddField(
            model_name="paciente",
            name="hipertensao",
            field=models.BooleanField(default=False, verbose_name="Hipertensão arterial (HAS)"),
        ),
    ]
