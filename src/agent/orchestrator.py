"""
agent/orchestrator.py — Orquestrador Multi-LLM

PAPEL NO SISTEMA:
    O coração do pipeline. Coordena todos os componentes:
    
    1. Coleta dados das tools em paralelo
    2. Distribui o contexto para 3 LLMs analistas especializados
    3. Consolida as análises com um LLM árbitro
    4. Retorna a decisão estruturada para o ResponseAgent

ARQUITETURA MULTI-LLM:
    
    ┌─────────────────────────────────────────────────────┐
    │                  ORQUESTRADOR                        │
    │                                                     │
    │  Contexto Rico ──┬──► LLM-1 Risco ──────┐          │
    │  (dados do       ├──► LLM-2 Perfil ─────┼──► Árbitro│
    │   cliente)       └──► LLM-3 Política ───┘          │
    │                                                     │
    │  PARALELO: os 3 LLMs rodam simultaneamente          │
    │  (não sequencialmente — menor latência)             │
    └─────────────────────────────────────────────────────┘

DECISÃO DO ÁRBITRO:
    O árbitro recebe as 3 análises e produz um JSON com:
    - decisao: APROVADO / APROVADO_PARCIAL / NEGADO
    - limite_aprovado: valor numérico ou null
    - confianca: 0.0 a 1.0
    - justificativa_consolidada: texto curto
"""

import json
import asyncio
from google import genai
from google.genai import types

from src.config import (
    GEMINI_API_KEY,
    MODEL_ANALISTA_RISCO,
    MODEL_ANALISTA_PERFIL,
    MODEL_ANALISTA_POLITICA,
    MODEL_ARBITRO,
    MAX_TOKENS_ANALISTA,
    MAX_TOKENS_ARBITRO,
    TEMPERATURE,
    MOCK_CLIENTES,
)
from src.tools.bank_tools import (
    consultar_saldo,
    verificar_limite_conta,
    verificar_limite_cartao,
    formatar_dados_para_prompt,
)


# ─── System Prompts dos LLMs Analistas ───────────────────────────────────────

SYSTEM_ANALISTA_RISCO = """
Você é um analista sênior de RISCO DE CRÉDITO do Banco PôneIU.
Sua especialidade: identificar sinais de risco financeiro.

Analise o pedido de aumento de limite focando em:
- Percentual atual do limite do cartão utilizado (>80% = alto risco)
- Menor saldo nos últimos 30 dias (baixo saldo = vulnerabilidade)
- Histórico de pagamentos (inadimplência = risco alto)
- Razão dívida/renda

Seja objetivo e técnico. Responda em JSON:
{
  "analise": "BAIXO_RISCO" | "MEDIO_RISCO" | "ALTO_RISCO",
  "recomendacao": "APROVAR" | "APROVAR_PARCIAL" | "NEGAR",
  "limite_sugerido": <número ou null>,
  "principais_fatores": ["fator1", "fator2"],
  "justificativa": "<máximo 60 palavras>"
}
"""

SYSTEM_ANALISTA_PERFIL = """
Você é um analista de PERFIL DE CLIENTE do Banco PôneIU.
Sua especialidade: avaliar o potencial e histórico positivo do cliente.

Analise o pedido focando em:
- Tempo de relacionamento com o banco (>2 anos = positivo)
- Score interno (>700 = excelente; 600-700 = bom; <600 = atenção)
- Segmento (Prime tem limites maiores)
- Renda mensal em relação ao limite solicitado

Seja objetivo. Responda em JSON:
{
  "analise": "PERFIL_EXCELENTE" | "PERFIL_BOM" | "PERFIL_FRACO",
  "recomendacao": "APROVAR" | "APROVAR_PARCIAL" | "NEGAR",
  "limite_sugerido": <número ou null>,
  "principais_fatores": ["fator1", "fator2"],
  "justificativa": "<máximo 60 palavras>"
}
"""

SYSTEM_ANALISTA_POLITICA = """
Você é o especialista em POLÍTICAS DE CRÉDITO do Banco PôneIU.
Sua especialidade: garantir que decisões seguem as regras internas.

Políticas vigentes:
- Limite máximo: 3x renda mensal para Standard; 5x para Prime
- Score mínimo: 600 para qualquer aprovação
- Clientes com <1 ano de relacionamento: teto de R$10.000
- Uso >90% do limite atual: bloqueio automático de aumento
- Pagamentos em atraso nos últimos 3 meses: negativa automática

Verifique conformidade. Responda em JSON:
{
  "conformidade": "APROVADO_PELA_POLITICA" | "APROVADO_PARCIAL" | "BLOQUEADO_PELA_POLITICA",
  "recomendacao": "APROVAR" | "APROVAR_PARCIAL" | "NEGAR",
  "limite_maximo_permitido": <número>,
  "regras_aplicadas": ["regra1", "regra2"],
  "justificativa": "<máximo 60 palavras>"
}
"""

SYSTEM_ARBITRO = """
Você é o Diretor de Crédito do Banco PôneIU.
Você recebe 3 análises independentes e toma a decisão final.

PRINCÍPIOS DE ARBITRAGEM:
1. Se todas as 3 análises concordam → siga o consenso
2. Se 2 de 3 concordam → siga a maioria, mas considere o dissidente
3. Se todas divergem → seja conservador (menor limite aprovado ou negue)
4. Política SEMPRE tem veto: se política negar, a decisão é NEGADA
5. Risco alto pode vetar mesmo com perfil bom

Responda APENAS com JSON válido, sem markdown, sem texto antes ou depois:
{
  "decisao": "APROVADO" | "APROVADO_PARCIAL" | "NEGADO",
  "limite_aprovado": <número ou null se negado>,
  "confianca": <0.1 a 1.0>,
  "justificativa_consolidada": "<máximo 80 palavras, em linguagem natural>",
  "votacao": {
    "risco": "<voto do analista de risco>",
    "perfil": "<voto do analista de perfil>",
    "politica": "<voto do analista de política>"
  },
  "divergencias_detectadas": ["<divergência se houver>"]
}
"""


class Orchestrator:
    """Orquestrador do pipeline Multi-LLM usando Gemini."""

    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    async def analyze(
        self,
        mensagem_cliente: str,
        cliente_id: str,
        historico_texto: str,
        kb_contexto: str,
    ) -> dict:
        """Pipeline completo de análise de crédito."""
        # ── Passo 1: Coletar dados das tools ──────────────────────────────
        dados_financeiros = await self._coletar_dados_tools(cliente_id)
        dados_cliente = MOCK_CLIENTES.get(cliente_id, {
            "nome": "Cliente",
            "segmento": "Standard",
            "renda_mensal": 3000,
            "tempo_relacionamento_anos": 1,
            "score_interno": 650,
            "historico_pagamentos": "Regular",
        })
        
        # ── Passo 2: Montar contexto rico para os analistas ───────────────
        contexto_completo = self._montar_contexto(
            mensagem_cliente=mensagem_cliente,
            dados_cliente=dados_cliente,
            dados_financeiros=dados_financeiros,
            historico_texto=historico_texto,
            kb_contexto=kb_contexto,
        )
        
        # ── Passo 3: Executar 3 LLMs analistas em PARALELO ───────────────
        print(" Executando análises paralelas - 3 Agentes Pensando sobre o caso")
        analises = await self._executar_analises_paralelas(contexto_completo)
        
        # ── Passo 4: Árbitro consolida a decisão ──────────────────────────
        print("Árbitro consolidando decisão...")
        decisao = await self._arbitrar(analises, contexto_completo)
        
        return decisao

    async def _coletar_dados_tools(self, cliente_id: str) -> str:
        """Chama as tools bancárias em paralelo."""
        loop = asyncio.get_event_loop()
        saldo, limite_conta, limite_cartao = await asyncio.gather(
            loop.run_in_executor(None, consultar_saldo, cliente_id),
            loop.run_in_executor(None, verificar_limite_conta, cliente_id),
            loop.run_in_executor(None, verificar_limite_cartao, cliente_id),
        )
        return formatar_dados_para_prompt(saldo, limite_conta, limite_cartao)

    def _montar_contexto(
        self,
        mensagem_cliente: str,
        dados_cliente: dict,
        dados_financeiros: str,
        historico_texto: str,
        kb_contexto: str,
    ) -> str:
        """Monta o contexto completo enviado aos analistas."""
        return f"""
            PEDIDO DO CLIENTE:
            "{mensagem_cliente}"

            PERFIL DO CLIENTE:
            • Nome: {dados_cliente.get('nome', 'N/A')}
            • Segmento: {dados_cliente.get('segmento', 'Standard')}
            • Renda mensal: R$ {dados_cliente.get('renda_mensal', 0):,.2f}
            • Tempo de relacionamento: {dados_cliente.get('tempo_relacionamento_anos', 0)} anos
            • Score interno: {dados_cliente.get('score_interno', 0)} pontos
            • Histórico de pagamentos: {dados_cliente.get('historico_pagamentos', 'N/A')}

            {dados_financeiros}

            HISTÓRICO RECENTE DA CONVERSA:
            {historico_texto or 'Primeira interação do cliente'}

            {kb_contexto}

            TAREFA:
            Analise o pedido do cliente e forneça sua recomendação técnica.
            """.strip()

    async def _executar_analises_paralelas(self, contexto: str) -> dict[str, dict]:
        """Executa os 3 LLMs analistas em paralelo."""
        task_risco = self._chamar_analista(
            system=SYSTEM_ANALISTA_RISCO, contexto=contexto,
            model=MODEL_ANALISTA_RISCO, nome="Risco",
        )
        task_perfil = self._chamar_analista(
            system=SYSTEM_ANALISTA_PERFIL, contexto=contexto,
            model=MODEL_ANALISTA_PERFIL, nome="Perfil",
        )
        task_politica = self._chamar_analista(
            system=SYSTEM_ANALISTA_POLITICA, contexto=contexto,
            model=MODEL_ANALISTA_POLITICA, nome="Política",
        )
        
        risco, perfil, politica = await asyncio.gather(
            task_risco, task_perfil, task_politica
        )
        
        return {
            "analise_risco": risco,
            "analise_perfil": perfil,
            "analise_politica": politica,
        }

    async def _chamar_analista(
        self, system: str, contexto: str, model: str, nome: str
    ) -> dict:
        """Chama um LLM analista e força a saída em JSON."""
        try:
            response = await self.client.aio.models.generate_content(
                model=model,
                contents=contexto,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS_ANALISTA,
                    response_mime_type="application/json"
                )
            )
            
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            
            return json.loads(raw_text)
            
        except json.JSONDecodeError:
            return {
                "recomendacao": "APROVAR_PARCIAL",
                "justificativa": f"Análise de {nome} não pôde ser parseada.",
                "erro": True,
            }
        except Exception as e:
            return {
                "recomendacao": "NEGAR",
                "justificativa": f"Erro na análise de {nome}: {str(e)[:50]}",
                "erro": True,
            }

    async def _arbitrar(self, analises: dict[str, dict], contexto_original: str) -> dict:
        """LLM árbitro consolida as análises em uma decisão final."""
        prompt_arbitro = f"""
                            Você recebeu 3 análises independentes sobre um pedido de crédito.
                            Consolide-as em uma decisão final.

                            ANÁLISE DE RISCO:
                            {json.dumps(analises['analise_risco'], ensure_ascii=False, indent=2)}

                            ANÁLISE DE PERFIL:
                            {json.dumps(analises['analise_perfil'], ensure_ascii=False, indent=2)}

                            ANÁLISE DE POLÍTICA:
                            {json.dumps(analises['analise_politica'], ensure_ascii=False, indent=2)}

                            CONTEXTO ORIGINAL:
                            {contexto_original[:800]}...

                            Tome a decisão final consolidada seguindo seus princípios de arbitragem.
                            """
        try:
            response = await self.client.aio.models.generate_content(
                model=MODEL_ARBITRO,
                contents=prompt_arbitro,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_ARBITRO,
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS_ARBITRO,
                    response_mime_type="application/json"
                )
            )
            
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            
            return json.loads(raw_text)
            
        except (json.JSONDecodeError, Exception) as e:
            return {
                "decisao": "APROVADO_PARCIAL",
                "limite_aprovado": None,
                "confianca": 0.5,
                "justificativa_consolidada": (
                    "Análise concluída com alguns dados inconclusivos. "
                    "Recomendamos que entre em contato com nossa central."
                ),
                "divergencias_detectadas": [f"Erro no árbitro: {str(e)[:50]}"],
            }