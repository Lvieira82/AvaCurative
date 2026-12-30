from django.db import models


class Paciente(models.Model):

    ORIGEM_CHOICES = [
        ('REDE_SOCIAL', 'Rede Social'),
        ('SITE', 'Site'),
        ('AMIGOS', 'Amigos'),
        ('OUTROS', 'Outros'),
        ('UBS', 'UBS'),
        ('PS', 'PS'),
        ('PROGRAMA_MELHOR_EM_CASA', 'Programa Melhor em Casa'),
        ('PACIENTES_ANTERIORES', 'Pacientes anteriores'),
    ]

    nome = models.CharField(max_length=200)
    endereco = models.CharField(max_length=255)
    telefone = models.CharField(max_length=20)
    data_nascimento = models.DateField()
    origem = models.CharField(max_length=30, choices=ORIGEM_CHOICES)
    email = models.EmailField(blank=True, null=True)
    ativo = models.BooleanField(default=True, db_index=True, verbose_name="Cadastro ativo")
    hipertensao = models.BooleanField(default=False, verbose_name="Hipertensão (HAS)")
    diabetes = models.BooleanField(default=False, verbose_name="Diabetes (DM)")
    lesoes = models.ManyToManyField(
        "consultas.LesaoAtendimento",
        blank=True,
        related_name="pacientes",
        verbose_name="Lesões identificadas no prontuário",
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome
