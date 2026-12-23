import json
import re
import unicodedata
from client import StackSpotAssistantClient
from logger import ToolLogger
from reasoning import ReasoningTracker
from storage import TaskStorage
from tools import TaskTools
from ui import Spinner, exibir_barra_comandos, exibir_menu

ACOES_DESTRUTIVAS = {"cancel_task", "delete_task"}
ALIASES_FERRAMENTAS = {
    "get_task_statistics": "get_stats",
    "search_tasks_by_category": "search_by_category",
}
VERBOS_ESCRITA = (
    "crie", "criar", "adicione", "adicionar", "agende", "agendar",
    "marque", "marcar", "registre", "registrar",
    "atualize", "atualizar", "altere", "alterar", "mude", "mudar",
    "conclua", "concluir", "finalize", "finalizar",
    "cancele", "cancelar", "delete", "deletar", "exclua", "excluir",
    "apague", "apagar", "remova", "remover",
)


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.strip().lower()


def _extrair_categoria(entrada: str) -> str:
    match = re.search(
        r"\bcategoria\s*(?:de|do|da|:)?\s*[\"']?([^\"'?,;.!\n]+)",
        entrada or "",
        flags=re.IGNORECASE,
    )
    if not match:
        return ""
    categoria = match.group(1).strip()
    return re.sub(r"\s+(por favor|pfv|pf)\s*$", "", categoria, flags=re.IGNORECASE).strip()


def confirmar_acao_destrutiva(storage: TaskStorage, ferramenta: str, parametros: dict) -> bool:
    task_id = str(parametros.get("task_id", "")).strip()
    tarefa = storage.buscar_por_id(task_id) if task_id else None
    titulo = tarefa["titulo"] if tarefa else task_id
    modo = str(parametros.get("modo", "cancelar")).strip().lower()

    if ferramenta == "cancel_task" or modo == "cancelar":
        print(f"\n⚠️  Confirmação: deseja cancelar '{titulo}' (ID: {task_id})? (s/n)")
        print("   (Soft delete: o status será alterado para 'Cancelada' sem apagar o registro.)")
    else:
        print(f"\n⚠️  Confirmação: deseja EXCLUIR permanentemente '{titulo}' (ID: {task_id})? (s/n)")

    return input("> ").strip().lower() == "s"


def main():
    client = StackSpotAssistantClient()
    storage = TaskStorage()
    tools = TaskTools(storage)
    logger = ToolLogger()
    reasoning_tracker = ReasoningTracker()

    exibir_menu()

    while True:
        try:
            exibir_barra_comandos(reasoning_tracker.exibir_no_terminal)
            entrada = input("Usuário: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAté logo!")
            break

        if not entrada:
            continue
        if entrada.lower() == "sair":
            print("Até logo!")
            break
        if entrada.lower() == "menu":
            exibir_menu()
            continue
        if entrada.lower() == "reasoning":
            ativo = reasoning_tracker.alternar_exibicao()
            estado = "ATIVADO" if ativo else "DESATIVADO"
            print(f"🧠 Exibição de reasoning: {estado}\n")
            continue

        entrada_norm = _normalizar(entrada)
        eh_acao_escrita = any(re.search(rf"\b{v}\b", entrada_norm) for v in VERBOS_ESCRITA)
        pede_estatisticas = (
            not eh_acao_escrita
            and any(p in entrada_norm for p in ("estatistica", "get_stats", "get_task_statistics", "total de tarefas"))
        )
        categoria_pedida = "" if eh_acao_escrita else _extrair_categoria(entrada)
        pede_categoria = bool(categoria_pedida)

        if pede_estatisticas:
            proxima_mensagem = (
                "[OBRIGATÓRIO: retorne SOMENTE JSON executar_ferramentas chamando get_stats "
                "com parametros vazios. NÃO invente números nem use placeholders.] "
                f"{entrada}"
            )
        elif pede_categoria:
            proxima_mensagem = (
                "[OBRIGATÓRIO: retorne SOMENTE JSON executar_ferramentas chamando search_by_category "
                f"com categoria='{categoria_pedida}'. NÃO invente tarefas, IDs nem use placeholders.] "
                f"{entrada}"
            )
        else:
            proxima_mensagem = entrada

        ids_destrutivos_processados: set[str] = set()
        stats_executado = False
        categoria_executada = False

        try:
            for etapa in range(1, 5):
                with Spinner("Consultando rede de agentes..."):
                    decisao = client.consultar_agente(proxima_mensagem)

                reasoning_tracker.processar(
                    etapa=etapa,
                    entrada_usuario=entrada,
                    status=decisao.status,
                    reasoning=decisao.reasoning,
                )

                if decisao.status in ("responder", "esclarecer"):
                    # Garante dados reais mesmo se a IA tentar responder estatísticas sem chamar a ferramenta
                    if pede_estatisticas and not stats_executado:
                        with Spinner("Executando get_stats()..."):
                            res = tools.executar("get_stats", {})
                        print("[Executando get_stats()]")
                        logger.registrar("get_stats", {}, res)
                        stats_executado = True

                        resumo = json.dumps(
                            [{"ferramenta": "get_stats", "parametros": {}, "resultado": res}],
                            ensure_ascii=False,
                        )
                        proxima_mensagem = (
                            "Resultado da execução das ferramentas (JÁ EXECUTADO COM SUCESSO — "
                            "não chame a ferramenta de novo, apenas formate os números reais abaixo "
                            "para o usuário, sem usar placeholders como X, Y, Z. "
                            "Retorne no formato JSON padrão com status 'responder', campo 'reasoning' "
                            "preenchido e o Markdown final dentro de 'mensagem'):\n"
                            f"{resumo}"
                        )
                        continue

                    # Garante dados reais mesmo se a IA tentar responder busca por categoria sem chamar a ferramenta
                    if pede_categoria and not categoria_executada:
                        params_cat = {"categoria": categoria_pedida}
                        with Spinner("Executando search_by_category()..."):
                            res = tools.executar("search_by_category", params_cat)
                        print("[Executando search_by_category()]")
                        logger.registrar("search_by_category", params_cat, res)
                        categoria_executada = True

                        resumo = json.dumps(
                            [{"ferramenta": "search_by_category", "parametros": params_cat, "resultado": res}],
                            ensure_ascii=False,
                        )
                        proxima_mensagem = (
                            "Resultado da execução das ferramentas (JÁ EXECUTADO COM SUCESSO — "
                            "não chame a ferramenta de novo. Monte uma tabela Markdown copiando "
                            "EXATAMENTE os IDs reais, títulos, prazos, horários, durações, categorias, "
                            "prioridades e status retornados, sem omitir nenhuma tarefa e sem inventar IDs 1, 2, 3. "
                            "Retorne no formato JSON padrão com status 'responder', campo 'reasoning' "
                            "preenchido e o Markdown final dentro de 'mensagem'):\n"
                            f"{resumo}"
                        )
                        continue

                    texto_final = decisao.mensagem or "Operação concluída."
                    print(f"\nIA: {texto_final}\n")
                    break

                if decisao.mensagem:
                    print(f"\nIA: {decisao.mensagem}")

                if not decisao.chamadas:
                    print()
                    break

                resultados_execucao = []
                for chamada in decisao.chamadas:
                    nome = ALIASES_FERRAMENTAS.get(chamada.ferramenta, chamada.ferramenta)
                    params = dict(chamada.parametros or {})

                    if nome in ACOES_DESTRUTIVAS:
                        task_id = str(params.get("task_id", "")).strip()

                        if task_id and task_id in ids_destrutivos_processados:
                            resultados_execucao.append({
                                "ferramenta": nome,
                                "parametros": params,
                                "resultado": {
                                    "sucesso": True,
                                    "aviso": "Ação já processada neste turno. Apenas confirme para o usuário.",
                                },
                            })
                            continue

                        if not confirmar_acao_destrutiva(storage, nome, params):
                            if task_id:
                                ids_destrutivos_processados.add(task_id)
                            res = {"sucesso": False, "mensagem": "Ação cancelada pelo usuário."}
                            logger.registrar(nome, params, res)
                            resultados_execucao.append({
                                "ferramenta": nome,
                                "parametros": params,
                                "resultado": res,
                            })
                            continue

                        if task_id:
                            ids_destrutivos_processados.add(task_id)

                    with Spinner(f"Executando {nome}()..."):
                        res = tools.executar(nome, params)

                    print(f"[Executando {nome}()]")
                    logger.registrar(nome, params, res)
                    if nome == "get_stats":
                        stats_executado = True
                    elif nome == "search_by_category" or (nome == "list_tasks" and params.get("categoria")):
                        categoria_executada = True

                    resultados_execucao.append({
                        "ferramenta": nome,
                        "parametros": params,
                        "resultado": res,
                    })

                resumo = json.dumps(resultados_execucao, ensure_ascii=False)
                proxima_mensagem = (
                    "Resultado da execução das ferramentas (JÁ EXECUTADO COM SUCESSO — "
                    "não chame a ferramenta de novo, apenas formate a resposta final para o usuário, "
                    "copiando exatamente todos os IDs, valores e tarefas retornados. "
                    "Retorne no formato JSON padrão com status 'responder', campo 'reasoning' "
                    "preenchido e o Markdown final dentro de 'mensagem'):\n"
                    f"{resumo}"
                )
            else:
                print("\n⚠️  Limite de etapas atingido neste turno. Tente reformular o pedido.\n")

        except Exception as erro:
            print(f"\nErro no processamento: {erro}\n")


if __name__ == "__main__":
    main()