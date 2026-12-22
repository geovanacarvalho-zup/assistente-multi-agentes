# Assistente Inteligente de Tarefas

Assistente de terminal em Python integrado a uma arquitetura multi-agente na **StackSpot AI** 

## O que ele faz

* Cria, lista, atualiza e busca tarefas por categoria
* Mostra estatísticas reais lidas direto do banco de dados
* Pede confirmação (`s/n`) antes de cancelar (*soft delete*) ou excluir tarefas
* Salva as tarefas em `persistencia/` + `tarefas_v3.db` e registra as chamadas em `logs/tool_executions.jsonl`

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

1. **Agentes na StackSpot AI:** crie os 8 agentes com os prompts de `agentes/` e os modelos acima, conecte todos ao **Orquestrador** e clique em **Salvar e Publicar**. *(Se estiver no mesmo workspace dos agentes originais, pode pular este passo.)*
2. **Variáveis de ambiente:** copie `.env.example` para `.env` e preencha:
   ```env
   STACKSPOT_REALM=seu_realm
   STACKSPOT_CLIENT_ID=seu_client_id
   STACKSPOT_CLIENT_KEY=sua_client_key
   STACKSPOT_AGENT_SLUG=slug_do_orquestrador
   ```
3. **Execução (PowerShell):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   python main.py
   ```

*(O banco `tarefas_v3.db` e as pastas `persistencia/` e `logs/` são criados automaticamente se não existirem. Nunca envie o `.env` para o Git.)*

## Exemplos de uso

* `Quero estudar Python amanhã às 19h por 2h`
* `Quais tarefas tenho pendentes?`
* `Mostre tarefas da categoria Saude`
* `Mostre minhas estatisticas`
* `Cancele a tarefa <id ou nome>`

Comandos internos: `menu` (mostra as opções novamente) e `sair` (encerra).