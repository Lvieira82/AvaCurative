from django.db import migrations, models


def consolidar_historico_clinico(apps, schema_editor):
    Paciente = apps.get_model("pacientes", "Paciente")
    Consulta = apps.get_model("consultas", "Consulta")
    banco = schema_editor.connection.alias

    for paciente in Paciente.objects.using(banco).all().iterator():
        consultas = Consulta.objects.using(banco).filter(paciente_id=paciente.pk)

        paciente.diabetes = consultas.filter(diabetes=True).exists()
        paciente.hipertensao = consultas.filter(hipertensao=True).exists()
        paciente.save(using=banco, update_fields=["diabetes", "hipertensao"])

        lesoes_ids = set()
        for consulta in consultas.iterator():
            lesoes_ids.update(
                consulta.lesoes.values_list("id", flat=True)
            )

        if lesoes_ids:
            paciente.lesoes.add(*lesoes_ids)


class Migration(migrations.Migration):
    dependencies = [
        ("pacientes", "0003_paciente_ativo"),
        ("consultas", "0018_remove_aviso_informativo_48h"),
    ]

    operations = [
        migrations.AddField(
            model_name="paciente",
            name="hipertensao",
            field=models.BooleanField(default=False, verbose_name="Hipertensão (HAS)"),
        ),
        migrations.AddField(
            model_name="paciente",
            name="diabetes",
            field=models.BooleanField(default=False, verbose_name="Diabetes (DM)"),
        ),
        migrations.AddField(
            model_name="paciente",
            name="lesoes",
            field=models.ManyToManyField(
                blank=True,
                related_name="pacientes",
                to="consultas.lesaoatendimento",
                verbose_name="Lesões identificadas no prontuário",
            ),
        ),
        migrations.RunPython(consolidar_historico_clinico, migrations.RunPython.noop),
    ]
