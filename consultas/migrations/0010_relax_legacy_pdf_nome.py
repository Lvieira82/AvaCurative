from django.db import migrations


def permitir_pdf_nome_legado_nulo(apps, schema_editor):
    """
    Compatibilidade com bancos de produção que ainda possuem a coluna
    legada pdf_nome em consultas_prescricao.

    O campo não existe mais no model Prescricao e não é utilizado pelo
    fluxo atual (o PDF é gerado sob demanda para impressão/e-mail). Como
    o ORM não envia essa coluna no INSERT, a restrição NOT NULL legada
    impede a criação de novas prescrições.
    """
    if schema_editor.connection.vendor != "postgresql":
        return

    tabela = "consultas_prescricao"
    coluna = "pdf_nome"

    with schema_editor.connection.cursor() as cursor:
        colunas = {
            item.name
            for item in schema_editor.connection.introspection.get_table_description(
                cursor, tabela
            )
        }

        if coluna not in colunas:
            return

        tabela_sql = schema_editor.quote_name(tabela)
        coluna_sql = schema_editor.quote_name(coluna)
        cursor.execute(
            f"ALTER TABLE {tabela_sql} ALTER COLUMN {coluna_sql} DROP NOT NULL"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("consultas", "0018_remove_aviso_informativo_48h"),
    ]

    operations = [
        migrations.RunPython(
            permitir_pdf_nome_legado_nulo,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
