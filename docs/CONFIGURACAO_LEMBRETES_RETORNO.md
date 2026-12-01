# Configuração dos lembretes de retorno

O Ava Curativos envia dois e-mails para o endereço cadastrado no usuário da profissional que finalizou a consulta:

- um dia antes da data do retorno;
- no próprio dia do retorno.

A profissional registra a data, o horário e o tipo de ferida no bloco **Agendar próximo atendimento** ao finalizar a consulta. O retorno fica vinculado à consulta de origem e ao paciente.

## Variáveis de ambiente no Render

Configure no serviço web:

- `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
- `EMAIL_HOST` (servidor SMTP do provedor de e-mail)
- `EMAIL_PORT=587` (ou a porta indicada pelo provedor)
- `EMAIL_USE_TLS=True`
- `EMAIL_USE_SSL=False`
- `EMAIL_HOST_USER` (conta remetente)
- `EMAIL_HOST_PASSWORD` (senha ou senha de aplicativo)
- `DEFAULT_FROM_EMAIL` (endereço remetente)

Não coloque senhas SMTP no código ou no repositório.

## Agendamento no Render

Crie um **Cron Job** diário para executar às 07:00, no fuso de Brasília, com o comando:

```bash
python manage.py enviar_lembretes_retorno
```

Se o Cron Job do Render estiver em UTC, ajuste o horário para corresponder a 07:00 em `America/Sao_Paulo` (normalmente 10:00 UTC).

O comando pode ser executado mais de uma vez no mesmo dia: os campos de controle impedem o reenvio de lembretes já enviados. Em caso de falha, a marcação não é gravada e o próximo processamento poderá tentar novamente.

## Implantação

Depois de publicar a branch:

```bash
python manage.py migrate
```

O endereço de e-mail da profissional deve estar preenchido no cadastro do usuário que finaliza a consulta. Os lembretes são enviados somente para esse endereço, não para o paciente.
