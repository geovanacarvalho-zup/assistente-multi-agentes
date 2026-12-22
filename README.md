# Assistente Inteligente de Tarefas

Assistente de terminal em Python integrado a uma arquitetura multi-agente na **StackSpot AI**.

## O que ele faz

* Cria, lista, atualiza e busca tarefas por categoria
* Mostra estatísticas reais lidas direto do banco de dados
* Pede confirmação (`s/n`) antes de cancelar (*soft delete*) ou excluir tarefas
* Exibe no terminal o raciocínio (*reasoning*) do Orquestrador e dos sub-agentes (pode ser ligado/desligado a qualquer momento)
* Salva as tarefas em `persistencia/` + `tarefas_v3.db` e registra logs em `logs/tool_executions.jsonl` e `logs/reasoning_trace.jsonl`

## Pré-requisitos

* **Python 3.10 ou superior**
* Conta e credenciais de API ativas na **StackSpot AI**

## Agentes (StackSpot AI)

Os *system prompts* completos ficam na pasta `agentes/`:

| Agente | Modelo | Arquivo |
| :--- | :--- | :--- |
| Orquestrador | OpenAI - GPT 4.1 | `agentes/agente_orquestrador.md` |
| Interpretador | OpenAI - GPT 5 Mini | `agentes/interpretador.md` |
| Planejador | Bedrock - Claude 4.5 Sonnet | `agentes/planejador.md` |
| Executor | OpenAI - GPT 4o mini | `agentes/executor.md` |
| Validador | OpenAI - GPT 4.1 mini | `agentes/validador.md` |
| Buscador | OpenAI - GPT 4.1 mini | `agentes/buscador.md` |
| Clarificador | OpenAI - GPT 4.1 mini | `agentes/clarificador.md` |
| Notificador | OpenAI - GPT 4o mini | `agentes/notificador.md` |

> Validador e Clarificador usam `GPT 4.1 mini` para reduzir a latência e manter as respostas em JSON mais estáveis no fluxo encadeado.

## Como rodar

1. **Agentes na StackSpot AI:** crie os 8 agentes com os prompts de `agentes/` e os modelos acima, conecte todos ao **Orquestrador** e clique em **Salvar e Publicar**. *(Se estiver no mesmo workspace dos agentes originais, pode pular este passo — apenas garanta que o prompt atualizado do `agente_orquestrador.md` com suporte a `reasoning` esteja publicado.)*

2. **Variáveis de ambiente:** copie `.env.example` para `.env` na raiz do projeto e preencha:
   ```env
   STACKSPOT_REALM=seu_realm
   STACKSPOT_CLIENT_ID=seu_client_id
   STACKSPOT_CLIENT_KEY=sua_client_key
   STACKSPOT_AGENT_SLUG=slug_do_orquestrador

   # Opcionais (valores padrão abaixo)
   SHOW_REASONING=true
   REASONING_LOG_PATH=logs/reasoning_trace.jsonl
   ```

3. **Instalação das dependências:** na pasta raiz do projeto, instale os pacotes necessários (só precisa rodar na primeira vez):
   ```bash
   pip install -r requirements.txt
   ```

4. **Execução:** na pasta raiz do projeto, inicie o assistente:
   ```bash
   python main.py
   ```

*(O banco `tarefas_v3.db` e as pastas `persistencia/` e `logs/` são criados automaticamente se não existirem. Nunca envie o `.env` para o Git.)*

## Exemplos de uso

* `Quero estudar Python amanhã às 19h por 2h`
* `Quais tarefas tenho pendentes?`
* `Mostre tarefas da categoria Saude`
* `Mostre minhas estatisticas`
* `Cancele a tarefa <id ou nome>`

### Comandos internos

Acima de cada entrada do usuário é exibida a barra de atalhos com o status atual do *reasoning*:

* `menu` — exibe novamente as opções do assistente
* `reasoning` — liga ou desliga a exibição do raciocínio dos agentes no terminal *(o log em `logs/reasoning_trace.jsonl` continua sendo gravado normalmente)*
* `sair` — encerra o programa