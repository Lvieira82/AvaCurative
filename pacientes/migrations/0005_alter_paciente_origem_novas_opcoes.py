from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pacientes", "0004_dados_clinicos_paciente"),
    ]

    operations = [
        migrations.AlterField(
            model_name="paciente",
            name="origem",
            field=models.CharField(
                max_length=30,
                choices=[
                    ("REDE_SOCIAL", "Rede Social"),
                    ("SITE", "Site"),
                    ("AMIGOS", "Amigos"),
                    ("OUTROS", "Outros"),
                    ("PACIENTES_ANTERIORES", "Pacientes anteriores"),
                    ("UBS", "UBS"),
                    ("PS", "PS"),
                    ("PROGRAMA_MELHOR_EM_CASA", "Programa Melhor em Casa"),
                ],
            ),
        ),
    ]
