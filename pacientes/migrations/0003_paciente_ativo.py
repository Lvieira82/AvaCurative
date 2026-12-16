from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pacientes", "0002_alter_paciente_origem")]
    operations = [migrations.AddField(model_name="paciente", name="ativo", field=models.BooleanField(db_index=True, default=True, verbose_name="Cadastro ativo"))]
