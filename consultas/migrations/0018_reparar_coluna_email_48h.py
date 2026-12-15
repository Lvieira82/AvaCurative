from django.db import migrations


def garantir_coluna_email_48h(apps, schema_editor):
    """
    Corrige ambientes em que o estado das migrations já avançou,
    mas a coluna email_48h_enviado_em não existe fisicamente.
    A operação é idempotente: não duplica a coluna se ela já existir.
    """
    RetornoConsulta = apps.get_model("consultas", "RetornoConsulta")
    tabela = RetornoConsulta._meta.db_table
    campo = RetornoConsulta._meta.get_field("email_48h_enviado_em")
    conexao = schema_editor.connection

    with conexao.cursor() as cursor:
        colunas = {
            coluna.name
            for coluna in conexao.introspection.get_table_description(
                cursor, tabela
            )
        }

    if campo.column not in colunas:
        schema_editor.add_field(RetornoConsulta, campo)


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0017_retornoconsulta_aviso_48h_estancado"),
    ]

    operations = [
        migrations.RunPython(
            garantir_coluna_email_48h,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
