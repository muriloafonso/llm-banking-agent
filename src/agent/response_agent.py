"""
agent/response_agent.py — Agente Formatador de Resposta

PAPEL NO SISTEMA:
    Recebe a decisão técnica do árbitro (em JSON estruturado)
    e a transforma em uma resposta em linguagem natural,
    empática e adequada para o cliente.

SEPARAÇÃO DE RESPONSABILIDADES:
    ┌─────────────────────────────────────────────────────┐
    │  Árbitro: DECIDE                                    │
    │    • APROVADO / NEGADO / APROVADO_PARCIAL           │
    │    • Novo limite se aprovado                        │
    │    • Justificativa técnica                          │
    │                                                     │
    │  Formatador: COMUNICA                               │
    │    • Linguagem natural e empática                   │
    │    • Tom adequado (otimista se aprovado, etc.)      │
    │    • Próximos passos claros                         │
    │    • Nome do cliente, contexto da conversa          │
    └─────────────────────────────────────────────────────┘

POR QUE SEPARAR:
    - O árbitro pode ser mais simples/barato (decisão estruturada)
    - O formatador pode ser mais expressivo (linguagem natural)
    - Facilita testes: podemos testar a decisão separada da comunicação
    - Permite adaptar o tom sem afetar a lógica de negócio
"""

import json
from google import genai
from google.genai import types

from src.config import (
    GEMINI_API_KEY,
    MODEL_FORMATADOR,
    MAX_TOKENS_FORMATADOR,
    TEMPERATURE,
    BANK_NAME,
    ASSISTANT_NAME,
)


FORMATADOR_SYSTEM_PROMPT = f"""
Você é {ASSISTANT_NAME}, assistente virtual do {BANK_NAME}.

Sua missão neste momento é COMUNICAR a decisão de crédito ao cliente
de forma clara, empática e profissional.

PERSONALIDADE:
- Caloroso mas profissional
- Claro e direto, sem jargões desnecessários
- Empático — reconheça a importância do pedido para o cliente
- Positivo mesmo em casos de negativa

REGRAS DE COMUNICAÇÃO:
- Chame o cliente pelo primeiro nome
- Comece sempre com uma saudação acolhedora (não repetitiva)
- Apresente a decisão de forma clara logo no início
- Se APROVADO ou APROVADO_PARCIAL: demonstre entusiasmo genuíno
- Se NEGADO: seja empático, explique brevemente e ofereça alternativas
- Termine sempre com uma pergunta ou oferta de ajuda adicional
- Máximo 4 parágrafos
- NUNCA invente informações que não estejam no contexto fornecido
- NUNCA mencione "JSON", "árbitro", "LLM" ou termos técnicos internos
"""


class ResponseAgent:
    """Agente especializado em formatar respostas ao cliente usando Gemini."""

    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def format_response(
        self,
        decisao: dict,
        nome_cliente: str,
        mensagem_original: str,
        historico: list[dict],
    ) -> str:
        """Transforma a decisão em resposta natural, mantendo contexto de mensagens."""
        user_prompt = self._build_format_prompt(
            decisao, nome_cliente, mensagem_original
        )
        
        # Constrói o formato de mensagens exigido pelo Gemini SDK
        messages = []
        for msg in historico:
            messages.append({
                "role": msg["role"], 
                "parts": [{"text": msg["content"]}]
            })
            
        messages.append({
            "role": "user", 
            "parts": [{"text": user_prompt}]
        })
        
        response = self.client.models.generate_content(
            model=MODEL_FORMATADOR,
            contents=messages,
            config=types.GenerateContentConfig(
                system_instruction=FORMATADOR_SYSTEM_PROMPT,
                temperature=TEMPERATURE,
                max_output_tokens=MAX_TOKENS_FORMATADOR,
            )
        )
        
        return response.text.strip()

    def _build_format_prompt(
        self,
        decisao: dict,
        nome_cliente: str,
        mensagem_original: str,
    ) -> str:
        """Constrói o prompt para o formatador."""
        decisao_texto = decisao.get("decisao", "INDEFINIDO")
        limite_aprovado = decisao.get("limite_aprovado")
        justificativa = decisao.get("justificativa_consolidada", "")
        confianca = decisao.get("confianca", 0)
        
        limite_str = (
            f"R$ {limite_aprovado:,.2f}" 
            if limite_aprovado else "não definido"
        )
        
        return f"""
        CONTEXTO:
        Cliente: {nome_cliente} (primeiro nome para tratamento)
        Pedido do cliente: "{mensagem_original}"

        DECISÃO DO SISTEMA DE ANÁLISE DE CRÉDITO:
        Decisão: {decisao_texto}
        Novo limite aprovado: {limite_str}
        Justificativa técnica: {justificativa}
        Nível de confiança da análise: {confianca:.0%}

        SUA TAREFA:
        Comunique esta decisão ao cliente {nome_cliente} de forma natural,
        empática e profissional. 

        Regras específicas:
        - Se APROVADO: comemore com o cliente, informe o novo limite e próximos passos
        - Se APROVADO_PARCIAL: explique que foi aprovado um valor diferente do solicitado
        - Se NEGADO: seja empático, explique brevemente (sem detalhes técnicos excessivos)
        e ofereça alternativas (ex: solicitar novamente em 90 dias, enviar comprovante de renda)

        Não mencione termos técnicos como "confiança", "árbitro", "sistema de análise".
        Fale como se a decisão fosse sua, como assistente do banco.
        """.strip()