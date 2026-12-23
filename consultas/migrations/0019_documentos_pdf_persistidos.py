from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0018_remove_aviso_informativo_48h"),
    ]

    operations = [
        migrations.AddField(
            model_name="consulta",
            name="pdf_arquivo",
            field=models.BinaryField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="consulta",
            name="pdf_nome",
            field=models.CharField(blank=True, default="", max_length=180),
        ),
        migrations.AddField(
            model_name="prescricao",
            name="pdf_arquivo",
            field=models.BinaryField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="prescricao",
            name="pdf_nome",
            field=models.CharField(blank=True, default="", max_length=180),
        ),
    ]
