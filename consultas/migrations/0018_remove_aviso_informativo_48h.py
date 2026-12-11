from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0017_retornoconsulta_aviso_48h_estancado"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="retornoconsulta",
            name="email_48h_enviado_em",
        ),
        migrations.RemoveField(
            model_name="retornoconsulta",
            name="aviso_48h_estancado",
        ),
    ]
