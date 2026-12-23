import json
import os
import re
import time
from datetime import date
import requests
from dotenv import load_dotenv
from pydantic import ValidationError
from models import AgentDecision

load_dotenv()


def _extrair_json_limpo(texto_bruto: str) -> str:
    bloco = re.search(r"```(?:json)?\s*(\{.*\})\s*```", texto_bruto, re.DOTALL)
    if bloco:
        return bloco.group(1).strip()

    inicio = texto_bruto.find("{")
    fim = texto_bruto.rfind("}")
    if inicio != -1 and fim != -1 and fim > inicio:
        return texto_bruto[inicio : fim + 1].strip()

    return texto_bruto.strip()


class StackSpotAssistantClient:
    def __init__(self):
        self.realm = os.getenv("STACKSPOT_REALM")
        self.client_id = os.getenv("STACKSPOT_CLIENT_ID")
        self.client_key = os.getenv("STACKSPOT_CLIENT_KEY")
        self.agent_slug = os.getenv("STACKSPOT_AGENT_SLUG")
        self.conversation_id: str | None = None
        self.historico: list[dict[str, str]] = []

        # Otimização: sessão reutilizável + cache do token OAuth
        self._session = requests.Session()
        self._access_token: str | None = None
        self._token_expira_em: float = 0.0

        if not all([self.realm, self.client_id, self.client_key, self.agent_slug]):
            raise ValueError("Credenciais da StackSpot não encontradas no arquivo .env.")

    def _obter_token(self) -> str:
        agora = time.time()
        if self._access_token and agora < self._token_expira_em:
            return self._access_token

        protocolo = "https://"
        dominio_idm = "idm.stackspot.com"
        url = f"{protocolo}{dominio_idm}/{self.realm}/oidc/oauth/token"
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_key,
        }
        resposta = self._session.post(url, data=payload, timeout=30)
        resposta.raise_for_status()
        dados_token = resposta.json()

        self._access_token = dados_token["access_token"]
        validade = int(dados_token.get("expires_in", 300))
        self._token_expira_em = agora + max(validade - 60, 30)
        return self._access_token

    def registrar_turno(self, autor: str, conteudo: str):
        self.historico.append({"autor": autor, "conteudo": conteudo})
        if len(self.historico) > 12:
            self.historico = self.historico[-12:]

    def consultar_agente(self, mensagem_atual: str) -> AgentDecision:
        token = self._obter_token()
        protocolo = "https://"
        dominio_genai = "genai-inference-app.stackspot.com"
        url = f"{protocolo}{dominio_genai}/v1/agent/{self.agent_slug}/chat"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        hoje = date.today().isoformat()
        user_prompt = f"Data atual: {hoje}\n\nEntrada atual:\n{mensagem_atual}"

        body = {
            "streaming": False,
            "user_prompt": user_prompt,
            "stackspot_knowledge": False,
            "return_ks_in_response": False,
            "use_conversation": True,
        }
        if self.conversation_id:
            body["conversation_id"] = self.conversation_id

        resposta = self._session.post(url, json=body, headers=headers, timeout=90)
        resposta.raise_for_status()

        dados_resposta = resposta.json()
        if dados_resposta.get("conversation_id"):
            self.conversation_id = dados_resposta["conversation_id"]

        conteudo_bruto = dados_resposta.get("message") or ""

        if not conteudo_bruto:
            raise ValueError(f"A StackSpot retornou 'message' vazio. Resposta: {dados_resposta}")

        conteudo_limpo = _extrair_json_limpo(conteudo_bruto)

        try:
            dados = json.loads(conteudo_limpo)
            return AgentDecision(**dados)
        except (json.JSONDecodeError, ValidationError):
            return AgentDecision(status="responder", mensagem=conteudo_bruto.strip())