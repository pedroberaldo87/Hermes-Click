# Hermes Click

<div align="center">

# Agora ou daqui a pouco?

Chegou um alerta no meio de outra tarefa?<br>Peça um lembrete sem digitar uma resposta.

**O Hermes Click adiciona três botões aos alertas automáticos na conversa privada com o bot do Telegram.**

[English](README.md) · **Português**

[![MIT](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.2](https://img.shields.io/badge/Hermes_Agent-%E2%89%A5_1.0.2-blueviolet?style=for-the-badge)
![Telegram](https://img.shields.io/badge/Telegram-private_chat-168ACD?style=for-the-badge)

[Recursos](#recursos) · [Instalação](#instalação) · [Uso](#uso) · [Privacidade](#privacidade-e-dados) · [Como funciona](#como-funciona)

Se o Click te ajuda, dê uma estrela ao repositório para que mais gente o encontre.

</div>

![Hermes toca na tela do celular ao lado de um sino azul e do nome Hermes Click](docs/cover.jpg)

### O que o Hermes Click faz

| Mark read | Remind in 5 min | Dismiss |
| :--- | :--- | :--- |
| Registre a leitura. | Agende um lembrete. | Dispense só este alerta. |

**Você decide o que quer rever sem sair do Telegram.**

```text
Alert · backup:weekly-12
Backup finished.

Local choice only. No approval.
[ Mark read ] [ Remind in 5 min ] [ Dismiss ]
```

<sub>Exemplo em texto. A interface do Click é em inglês.</sub>

## Sobre

| O Click | O Click não |
| :--- | :--- |
| Recebe saídas de tarefas cron escolhidas e eventos locais | intercepta todas as mensagens do Hermes |
| Envia para uma conversa privada | envia para grupos ou tópicos |
| Salva sua escolha localmente | altera o sistema de origem |
| Agenda um lembrete para daqui a cinco minutos | garante entrega no horário exato |

> [!WARNING]
> O primeiro toque válido já registra a escolha. O aviso e a edição da mensagem são confirmações. Nenhum botão aprova tarefas, executa comandos ou aciona o agente.

> [!NOTE]
> **Testado** no Linux e no macOS com Telegram simulado. [Casos de teste](tests/test_click.py)

## Recursos

<table><tr>
<td width="50%" valign="top">
<h3>Reveja só o que importa</h3>
O lembrete fica na fila mesmo após reiniciar.
<ul><li>Um lembrete por alerta</li><li>Só Mark read no lembrete</li></ul>
<kbd>Telegram</kbd>
</td>
<td width="50%" valign="top">
<h3>Escolha o que receber</h3>
Escolha tarefas ou envie eventos locais.
<ul><li>Seleção pelo ID da tarefa</li><li>Filtro de eventos repetidos</li></ul>
<kbd>Hermes cron</kbd> <kbd>CLI</kbd>
</td></tr></table>

<details><summary>Testes e limites</summary>

- **Os 12 testes passaram três vezes em cada plataforma.**
  - Linux: Docker, Python 3.14, python-telegram-bot 22.6.
  - macOS: carregador de plugins e agendador cron reais do Hermes 1.0.2.
- Os testes cobrem toques simultâneos e repetidos, reinícios, falhas de edição, rotas e permissões.
- Esta versão não foi testada com Telegram real nem instalada pelo catálogo.
- Tradução com auxílio de IA, sem revisão confirmada por falante nativo.

</details>

## Instalação

| Requisito | Detalhes |
| :--- | :--- |
| Hermes Agent 1.0.2+ | Perfil individual no macOS ou Linux |
| Python 3.11+ | Ambiente do Hermes com dependências do Telegram |
| Gateway do Telegram | Inicie uma conversa privada com o bot já configurado. |

1. Copie o conteúdo do repositório, exceto `.git`, para `plugins/hermes-click` dentro do perfil ativo.
2. Nesse perfil, execute `hermes plugins enable hermes-click --no-allow-tool-override`.
3. Configure o destinatário abaixo antes de reiniciar o gateway.

## Configuração

- Use o caminho absoluto do perfil, sem links simbólicos. A pasta deve pertencer a você e ter modo `0700`.
- Substitua os dois IDs numéricos e `daily`. Use seu ID pessoal e o ID do bot, **nunca o token**.

```sh
PROFILE="${HERMES_HOME:-$HOME/.hermes}"
CLICK="$PROFILE/plugins/hermes-click/__init__.py"
python3 "$CLICK" --home "$PROFILE" init \
  --bot 51 --user 42 --job daily
hermes config set \
  platforms.hermesclick.enabled true
```

Reinicie o gateway quando for seguro. Execute o comando duas vezes com alguns segundos de intervalo. Confira se `heartbeat` aumenta antes de redirecionar uma tarefa.

```sh
python3 "$CLICK" --home "$PROFILE" status
```

<details><summary>Seleção de tarefas, diagnóstico e remoção</summary>

- Repita `--job` para cada ID existente ou omita a opção para usar só eventos locais.
- Use de 1 a 48 caracteres: letras ASCII, números, `_` ou `-`.
- Se `heartbeat` parar, confira perfil, ID do bot, gateway e permissões.
- Restaure os destinos anteriores do cron antes de desativar o Click.
- Pare o gateway antes de mover `plugin-data/hermes-click` para um backup privado.
- `init` não sobrescreve dados. Uma nova configuração para outra máquina, usuário, bot ou lista de tarefas não reaproveita botões nem lembretes.

</details>

## Uso

| Onde | Como usar |
| :--- | :--- |
| Hermes cron | Na tarefa `daily`, use `deliver: hermesclick:daily` e `wrap_response: false`. Troque `daily` pelo ID exato. |
| Script local | Envie um objeto JSON pela entrada padrão no mesmo terminal. |

```sh
python3 "$CLICK" --home "$PROFILE" emit <<'JSON'
{
  "event": "backup:weekly-12",
  "summary": "Backup finished."
}
JSON
```

> [!WARNING]
> `queued` indica entrada na fila local, não entrega no Telegram. O cron exige um `heartbeat` de até 20 segundos. Eventos locais entram mesmo offline. O Click não usa destino alternativo.

<details><summary>Limites de entrada e estado da entrega</summary>

- Use apenas texto, em uma linha não vazia de até 500 caracteres. O cron compacta espaços e quebras comuns antes da validação.
- Ambas as entradas rejeitam U+2028, U+2029 e caracteres restantes da categoria C do Unicode.
- IDs locais: de 1 a 96 letras ASCII, dígitos ou `_.:-`. Comece com letra ou dígito.
- Repetir o ID com o mesmo texto retorna `duplicate`. Mudar só o texto gera erro. Cada nova execução cron tem um ID próprio.
- `uncertain`: confira a conversa antes de criar outro evento. O Click não repete envios sem confirmação.
- `attaching`: os botões podem faltar. Se aparecerem, podem funcionar até o uso ou a expiração.
- `sent`: o Telegram retornou a mensagem e os botões esperados. Isso não comprova leitura.
- `done`: escolha salva. Edição do comprovante (`edited`): pendente `0`, sem confirmação `-1`, concluída `1`.

</details>

## Privacidade e dados

| Onde | Dados |
| :--- | :--- |
| Telegram | ID do evento, texto, botões, respostas aos toques e confirmações pelo bot do gateway |
| SQLite | `plugin-data/hermes-click/events.db` em texto claro e arquivo temporário de transações no perfil |
| Agente | O Click não envia escolhas ao modelo. Respostas comuns seguem as regras do gateway. |

<details><summary>Acesso e retenção</summary>

- Texto, IDs, horários, lista de tarefas, rota, escolhas e registros de entrega ficam salvos até você apagar os dados.
- O Click usa o cliente Telegram do gateway. Não faz consultas próprias de atualizações, não inicia subprocessos, não lê arquivos de token nem envia telemetria.
- Hermes e Telegram têm políticas próprias de retenção.

</details>

> [!IMPORTANT]
> Use apenas fontes confiáveis. Processos da sua conta podem ler ou alterar o banco. Não inclua segredos nos alertas.

## Como funciona

| Hermes cron / CLI ⇄ SQLite ⇄ Hermes gateway ⇄ Telegram |
| :--- |

- `register` conecta a rota de envio `hermesclick` e o receptor de toques do Telegram dentro do gateway.
- `tick` consulta a fila a cada quatro segundos em condições normais. Envia o texto e vincula o ID antes de adicionar botões. Falhas e filas podem atrasar a entrega.
- `consume` confere bot, usuário, conversa, mensagem, hash do botão e validade de sete dias. Uma transação invalida as opções da mensagem e agenda o lembrete, se solicitado.

[Implementação](__init__.py) · [Manifesto](plugin.yaml)

## Desenvolvimento

Na raiz do repositório, no ambiente Python do Hermes:

```sh
python -m unittest discover -s tests -v
hermes plugins validate .
```

## Segurança

Informe vulnerabilidades ao responsável em particular. Não envie tokens, alertas reais nem bancos de dados.

## Como contribuir

Inclua um teste de regressão com dados fictícios ao alterar o comportamento.

## Licença

[MIT](LICENSE) · Colaboradores do Hermes Click

Projeto independente, sem vínculo nem endosso da Nous Research, do Telegram ou do python-telegram-bot.

<details><summary>Créditos e avisos</summary>

- O responsável pelo projeto definiu o produto e os limites de segurança. Um agente de IA escreveu o código e os testes.
- O Hermes Agent é um projeto da Nous Research sob licença MIT. O Click não inclui código do Hermes nem do SDK.

</details>
