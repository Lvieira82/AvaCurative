from django.db import migrations, models


LESOES = [
    "Úlcera venosa",
    "Úlcera arterial",
    "Úlcera associada à insuficiência linfática",
    "Úlcera mista (arteriovenosa)",
    "Ferida operatória",
    "Pós-operatória",
    "Amputação",
    "Deiscência cirúrgica",
    "Lesão por pressão",
    "Skin tears",
    "Queimadura",
    "Ferida oncológica",
    "Em investigação",
    "Ferida periestomal",
    "Ferida traumática",
    "Neuropática",
    "Martorell",
    "Ferida associada a infecções fúngicas",
    "Ferida associada a infecções virais",
    "Ferida associada a abscesso",
    "Fascite necrosante",
    "Celulite infecciosa",
    "Erisipela bolhosa",
    "Erisipela clássica",
    "Ferida associada à anemia falciforme",
    "Epidermólise bolhosa",
    "Síndrome de Fournier",
    "Estomas",
    "Outras",
]


def cadastrar_lesoes(apps, schema_editor):
    Lesao = apps.get_model("consultas", "LesaoAtendimento")
    for ordem, nome in enumerate(LESOES, start=1):
        Lesao.objects.get_or_create(
            nome=nome,
            defaults={"ordem": ordem, "ativo": True},
        )


def remover_lesoes(apps, schema_editor):
    Lesao = apps.get_model("consultas", "LesaoAtendimento")
    Lesao.objects.filter(nome__in=LESOES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0013_alter_agendaconsulta_options_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="LesaoAtendimento",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=120, unique=True)),
                ("ordem", models.PositiveSmallIntegerField(default=0)),
                ("ativo", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["ordem", "nome"],
                "verbose_name": "Tipo de lesão",
                "verbose_name_plural": "Tipos de lesão",
            },
        ),
        migrations.AddField(
            model_name="consulta",
            name="lesoes",
            field=models.ManyToManyField(
                blank=True,
                related_name="consultas",
                to="consultas.lesaoatendimento",
                verbose_name="Lesões atendidas",
            ),
        ),
        migrations.RunPython(cadastrar_lesoes, remover_lesoes),
    ]
