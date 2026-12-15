import re
import unicodedata

from django.db import migrations


def migrar_comorbidades_e_unificar_lesoes(apps, schema_editor):
    Paciente = apps.get_model("pacientes", "Paciente")
    Consulta = apps.get_model("consultas", "Consulta")
    LesaoAtendimento = apps.get_model("consultas", "LesaoAtendimento")
    banco = schema_editor.connection.alias

    # Consolida o histórico: se qualquer consulta antiga marcou DM/HAS,
    # a condição passa a constar uma única vez no cadastro do paciente.
    for paciente in Paciente.objects.using(banco).all().iterator():
        consultas = Consulta.objects.using(banco).filter(paciente_id=paciente.pk)
        atualizacoes = {}
        if consultas.filter(diabetes=True).exists() and not paciente.diabetes:
            atualizacoes["diabetes"] = True
        if consultas.filter(hipertensao=True).exists() and not paciente.hipertensao:
            atualizacoes["hipertensao"] = True
        if atualizacoes:
            Paciente.objects.using(banco).filter(pk=paciente.pk).update(**atualizacoes)

    # Unifica somente nomes de lesões que diferem por caixa ou espaços.
    # Não remove lesões clínicas distintas nem registros de consultas.
    Through = Consulta.lesoes.through
    source_field = Consulta.lesoes.field.m2m_reverse_name()
    target_field = Consulta.lesoes.field.m2m_field_name()
    grupos = {}

    # Materializa antes das exclusões para não alterar o cursor em iteração.
    for lesao in list(LesaoAtendimento.objects.using(banco).order_by("pk")):
        nome_normalizado = unicodedata.normalize("NFKD", (lesao.nome or "").strip())
        nome_sem_acentos = "".join(
            caractere for caractere in nome_normalizado
            if not unicodedata.combining(caractere)
        )
        chave = re.sub(r"\s+", " ", nome_sem_acentos).casefold()
        if not chave:
            continue
        if chave not in grupos:
            grupos[chave] = lesao
            continue

        principal = grupos[chave]
        # Se a entrada duplicada estiver ativa e a principal inativa,
        # mantém o tipo disponível no formulário após a consolidação.
        if lesao.ativo and not principal.ativo:
            principal.ativo = True
            principal.save(using=banco, update_fields=["ativo"])
        vinculacoes = list(
            Through.objects.using(banco).filter(
                **{source_field + "_id": lesao.pk}
            ).values_list(target_field + "_id", flat=True)
        )

        for consulta_id in vinculacoes:
            Through.objects.using(banco).get_or_create(
                **{
                    source_field + "_id": principal.pk,
                    target_field + "_id": consulta_id,
                }
            )

        lesao.delete(using=banco)


def restaurar_comorbidades_nas_consultas(apps, schema_editor):
    Paciente = apps.get_model("pacientes", "Paciente")
    Consulta = apps.get_model("consultas", "Consulta")
    banco = schema_editor.connection.alias

    for paciente in Paciente.objects.using(banco).all().iterator():
        Consulta.objects.using(banco).filter(paciente_id=paciente.pk).update(
            diabetes=paciente.diabetes,
            hipertensao=paciente.hipertensao,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("pacientes", "0003_paciente_comorbidades"),
        ("consultas", "0018_remove_aviso_informativo_48h"),
    ]

    operations = [
        migrations.RunPython(
            migrar_comorbidades_e_unificar_lesoes,
            restaurar_comorbidades_nas_consultas,
        ),
        migrations.RemoveField(
            model_name="consulta",
            name="diabetes",
        ),
        migrations.RemoveField(
            model_name="consulta",
            name="hipertensao",
        ),
    ]
