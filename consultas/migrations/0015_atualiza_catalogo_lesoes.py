from django.db import migrations


def atualizar_catalogo(apps, schema_editor):
    Lesao = apps.get_model("consultas", "LesaoAtendimento")
    Lesao.objects.filter(nome="Fascite necrose").update(nome="Fascite necrosante")
    Lesao.objects.get_or_create(
        nome="Outras",
        defaults={"ordem": 29, "ativo": True},
    )


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0014_catalogo_lesoes"),
        ("consultas", "0014_retornoconsulta_lembretes_suspensos"),
    ]

    operations = [
        migrations.RunPython(atualizar_catalogo, migrations.RunPython.noop),
    ]
