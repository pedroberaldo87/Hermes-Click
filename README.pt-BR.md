# Hermes Click

<div align="center">

# Um clique. Sem digitar.

Qual atualização você quer ver primeiro?<br>Toque na opção e o Hermes continua a conversa.

**Responda a perguntas e gerencie alertas na conversa privada do Telegram.**

[English](README.md) · **Português**

[![GitHub stars](https://img.shields.io/github/stars/pedroberaldo87/Hermes-Click?style=for-the-badge&logo=github)](https://github.com/pedroberaldo87/Hermes-Click/stargazers)
[![MIT](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.2](https://img.shields.io/badge/Hermes_Agent-%E2%89%A5_1.0.2-blueviolet?style=for-the-badge)
![Telegram](https://img.shields.io/badge/Telegram-private_chat-168ACD?style=for-the-badge)

[Recursos](#recursos) · [Instalação](#instalação) · [Uso](#uso) · [Privacidade](#privacidade-e-dados) · [Como funciona](#como-funciona)

**Dê uma estrela ao repositório para ajudar outras pessoas a encontrar o Hermes Click.**

</div>

![Hermes toca na tela do celular ao lado de um sino azul e do nome Hermes Click](docs/cover.jpg)

### O que o Hermes Click faz

<table>
<tr>
<td width="50%" valign="top">
<ul><li><b>Escolha as tarefas do cron</b></li><li><b>Envie alertas por scripts locais</b></li></ul>
</td>
<td width="50%" valign="top">
<ul><li><b>Peça um lembrete por alerta</b></li><li><b>Salve suas escolhas no perfil</b></li></ul>
</td>
</tr>
</table>

**Dispense o alerta de agora sem silenciar os próximos.**

<p align="center"><sub>As opções acompanham o idioma da conversa. Os controles dos alertas locais são em inglês.</sub></p>

## Sobre

| O Click | O Click não |
| :--- | :--- |
| Recebe saídas de tarefas cron escolhidas e eventos locais | intercepta todas as mensagens do Hermes |
| Envia para uma conversa privada | envia para grupos ou tópicos |
| Salva sua escolha localmente | altera o sistema de origem |
| Agenda um lembrete para daqui a cinco minutos | garante entrega no horário exato |

> [!WARNING]
> O primeiro toque válido conta. Em perguntas, a opção escolhida equivale a uma mensagem sua. Nos alertas locais, o toque só registra a escolha ou agenda o lembrete. Nenhum dos dois substitui uma autorização.

> [!NOTE]
> Veja os testes de [conversas](tests/test_choices.py) e [alertas](tests/test_click.py).

## Recursos

### Escolha o que ler primeiro

Exemplo real do Telegram com dados fictícios. Ao tocar em **Project updates**, você recebe a novidade do projeto na mesma conversa.

<table><tr>
<td width="50%" valign="top"><img src="docs/choices.png" width="100%" alt="Resumo com duas opções"></td>
<td width="50%" valign="top"><img src="docs/reply.png" width="100%" alt="Escolha registrada e resposta do Hermes"></td>
</tr></table>

### Alertas locais

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/alert.png" width="100%" alt="Alerta com três botões">
<h3>Agora ou depois?</h3>
<p>Sem tempo? Toque em <b>Remind in 5 min</b>.</p>
<ul><li>Mark read registra a leitura</li><li>Dismiss dispensa o alerta</li></ul>
<p><kbd>Telegram</kbd></p>
</td>
<td width="50%" valign="top">
<img src="docs/receipt.png" width="100%" alt="Confirmação do lembrete">
<h3>Confira o horário</h3>
<p>A confirmação mostra a hora do lembrete.</p>
<ul><li>Horário em UTC</li><li>Só Mark read no lembrete</li></ul>
<p><kbd>Telegram</kbd></p>
</td>
</tr>
</table>

<details><summary>Recursos e testes</summary>

- Os lembretes continuam na fila mesmo se o gateway reiniciar.
- O Click filtra eventos repetidos e só aceita alertas do cron das tarefas selecionadas.
- Testes da versão original de alertas:
  - Linux: Docker, Python 3.14, python-telegram-bot 22.6.
  - macOS: carregador de plugins e agendador cron reais do Hermes 1.0.2.
- Os testes cobrem toques simultâneos e repetidos, reinícios, falhas de edição, rotas e permissões.
- No Telegram real, um alerta local chegou com três botões. O toque em **Remind in 5 min** agendou o lembrete e atualizou a mensagem. Instalação pelo catálogo ainda não testada.
- Tradução com auxílio de IA, sem revisão confirmada por falante nativo.

</details>

## Instalação

**[Novidades da versão 0.2.1](CHANGELOG.md)** · As respostas usam duas interfaces internas do Hermes: uma confirma que uma execução agendada tem exatamente um destinatário privado e a outra pergunta ao adaptador do Telegram quem pode tocar num botão. A identidade da conversa vem do leitor de sessão documentado do Hermes. Uma atualização do Hermes pode quebrar uma das verificações; nesse caso o plugin se recusa a enviar. Instalação manual, não pelo catálogo.

| Requisito | Detalhes |
| :--- | :--- |
| Hermes Agent 1.0.2+ | Perfil individual no macOS ou Linux |
| Python 3.11+ | Ambiente do Hermes com dependências do Telegram |
| Gateway do Telegram | Inicie uma conversa privada com o bot já configurado. |

1. Baixe e descompacte o repositório. Abra o terminal na pasta que contém `plugin.yaml`.
2. Confira se `HERMES_HOME` aponta para o perfil ativo. O padrão é `~/.hermes`.
3. Para uma instalação nova, execute o bloco abaixo. Continue no mesmo terminal.

```sh
PROFILE=${HERMES_HOME:-$HOME/.hermes}
DIR="$PROFILE/plugins/hermes-click"
mkdir -p "$PROFILE/plugins" &&
  mkdir "$DIR" &&
  cp __init__.py choices.py plugin.yaml \
    "$DIR/" &&
  hermes plugins enable \
    hermes-click \
    --no-allow-tool-override
```

## Configuração

### Perguntas na conversa (opcional)

A partir da versão 0.2.0 (inclusive a 0.2.1), instale os três arquivos acima juntos. Para atualizar uma instalação manual, faça backup da pasta do plugin e substitua somente esses arquivos. Preserve os bancos de dados. Não é preciso executar `init` para usar apenas perguntas.

A permissão abaixo permite que o plugin envie a resposta ao agente como uma mensagem sua. Ative-a apenas em um plugin de confiança.

```sh
hermes config set \
  plugins.entries.hermes-click.allow_gateway_injection \
  true
```

Reinicie o gateway quando for seguro e use uma conversa nova. Experimente: “Pergunte se quero um resumo ou o relatório completo”. O Hermes pode usar os botões nativos de `clarify`. Quando a alternativa seria listar opções em texto, `hermes_click` oferece de 2 a 8 respostas. O agente escolhe o formato. Você também pode digitar. Para desativar a permissão, troque `true` por `false` e reinicie o gateway.

Uma rotina com agente pode fazer uma pergunta para um único destinatário privado do Telegram. O toque inicia outro turno na conversa, sem retomar a rotina. A saída de um script não vira uma pergunta automaticamente.

### Alertas locais (opcional)

- Use o caminho absoluto do perfil, sem links simbólicos. A pasta deve pertencer a você e ter modo `0700`.
- Substitua os dois IDs numéricos e `daily`. Use seu ID pessoal e o ID do bot, **nunca o token**.

Se usar apenas alertas locais, retire `--job daily`.

```sh
click_alert() {
  python3 "$DIR/__init__.py" \
    --home "$PROFILE" "$@"
}
click_alert init \
  --bot 51 --user 42 --job daily
hermes config set \
  platforms.hermesclick.enabled \
  true
```

Reinicie o gateway quando for seguro. Execute o comando duas vezes com alguns segundos de intervalo. Confira se `heartbeat` aumenta antes de redirecionar uma tarefa.

```sh
click_alert status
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

### Alertas locais

| Onde | Como usar |
| :--- | :--- |
| Hermes cron | Na tarefa `daily`, use `deliver: hermesclick:daily` e `wrap_response: false`. Troque `daily` pelo ID exato. |
| Script local | Envie um objeto JSON pela entrada padrão no mesmo terminal. |

```sh
click_alert emit <<'JSON'
{
  "event": "backup:weekly-12",
  "summary": "Backup finished."
}
JSON
```

Envie o mesmo evento de novo. O resultado deve ser `duplicate`, sem criar outro alerta.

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
- `done`: escolha salva. Edição da confirmação (`edited`): pendente `0`, sem confirmação `-1`, concluída `1`.

</details>

## Privacidade e dados

As opções de conversa expiram em 24 horas. O plugin guarda referências de sessão, rota e hashes em `replies/choices.sqlite` no diretório de dados do plugin. A limpeza dos registros expirados ocorre no próximo acesso ao banco. Isso não apaga o histórico do Telegram nem do Hermes.

| Onde | Dados |
| :--- | :--- |
| Telegram | ID do evento, texto, botões, respostas aos toques e confirmações pelo bot do gateway |
| SQLite | `plugin-data/hermes-click/events.db` em texto claro e arquivo temporário de transações no perfil |
| Agente | A pergunta e a resposta escolhida entram na conversa e podem chegar ao provedor do modelo. Os recibos de alertas locais não são encaminhados ao agente. |

<details><summary>Acesso e retenção</summary>

- Texto, IDs, horários, lista de tarefas, rota, escolhas e registros de entrega ficam salvos até você apagar os dados.
- O Click usa o cliente Telegram do gateway. Não faz consultas próprias de atualizações, não inicia subprocessos, não lê arquivos de token nem envia telemetria.
- Hermes e Telegram têm políticas próprias de retenção.

</details>

> [!IMPORTANT]
> Use apenas fontes confiáveis. Processos da sua conta podem ler ou alterar o banco. Não inclua segredos nos alertas.

## Como funciona

| Hermes cron / CLI ⇄ SQLite ⇄ Gateway ⇄ Telegram |
| :--- |

- `register` conecta a rota de envio `hermesclick` e o receptor de toques do Telegram dentro do gateway.
- `tick` consulta a fila a cada quatro segundos em condições normais. Envia o texto e vincula o ID antes de adicionar botões. Falhas e filas podem atrasar a entrega.
- `consume` confere bot, usuário, conversa, mensagem, hash do botão e validade de sete dias. Uma transação invalida as opções da mensagem e agenda o lembrete, se solicitado.

<details><summary>Arquivos do plugin</summary>

[Implementação](__init__.py) · [Manifesto](plugin.yaml)

</details>

## Desenvolvimento

Na raiz do repositório, no ambiente Python do Hermes:

```sh
python -m unittest discover \
  -s tests -v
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