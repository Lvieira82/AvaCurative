from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pacientes', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='paciente',
            name='origem',
            field=models.CharField(
                choices=[
                    ('REDE_SOCIAL', 'Rede Social'),
                    ('SITE', 'Site'),
                    ('AMIGOS', 'Amigos'),
                    ('OUTROS', 'Outros'),
                    ('PACIENTES_ANTERIORES', 'Pacientes anteriores'),
                ],
                max_length=20,
            ),
        ),
    ]
