from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="AuditoriaSistema",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("evento", models.CharField(db_index=True, max_length=80)),
                ("metodo", models.CharField(max_length=10)),
                ("caminho", models.CharField(max_length=500)),
                ("status_http", models.PositiveSmallIntegerField()),
                ("endereco_ip", models.GenericIPAddressField(blank=True, null=True)),
                ("agente_usuario", models.CharField(blank=True, max_length=300)),
                ("criado_em", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("usuario", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="eventos_auditoria_sistema", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "Registro de auditoria", "verbose_name_plural": "Registros de auditoria", "ordering": ["-criado_em"]},
        ),
        migrations.AddIndex(model_name="auditoriasistema", index=models.Index(fields=["usuario", "-criado_em"], name="usuarios_au_usuario_9e32a1_idx")),
        migrations.AddIndex(model_name="auditoriasistema", index=models.Index(fields=["evento", "-criado_em"], name="usuarios_au_evento_2b2b7a_idx")),
    ]
