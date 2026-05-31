"""
config.py — Configurações centralizadas do projeto

Este arquivo centraliza todas as configurações do sistema:
- Modelos LLM a usar
- Parâmetros de geração
- Configurações de memória
- Dados do cliente mockado
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── Chaves de API ───────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# ─── Modelos LLM ─────────────────────────────────────────────────────────────
# Utilizando a família Flash por ser otimizada para velocidade e paralelismo
MODEL_PRINCIPAL         = os.getenv("MODEL_PRINCIPAL",         "gemini-2.5-flash")

MODEL_ANALISTA_RISCO    = os.getenv("MODEL_ANALISTA_RISCO",    "gemini-2.5-flash")
MODEL_ANALISTA_PERFIL   = os.getenv("MODEL_ANALISTA_PERFIL",   "gemini-2.5-flash")
MODEL_ANALISTA_POLITICA = os.getenv("MODEL_ANALISTA_POLITICA", "gemini-2.5-flash")
MODEL_ARBITRO           = os.getenv("MODEL_ARBITRO",           "gemini-2.5-flash")
MODEL_FORMATADOR        = os.getenv("MODEL_FORMATADOR",        "gemini-2.5-flash")

# ─── Parâmetros de Geração ───────────────────────────────────────────────────
MAX_TOKENS_ANALISTA   = 400   # Análises curtas e objetivas
MAX_TOKENS_ARBITRO    = 500   # Decisão com justificativa
MAX_TOKENS_FORMATADOR = 600  # Resposta completa ao cliente
TEMPERATURE           = 0.3   # Baixa temperatura = mais consistente

# ─── Memória e KB ────────────────────────────────────────────────────────────
MAX_MEMORY_TURNS = 5  # Número de interações anteriores a manter
KB_TOP_K = 3          # Número de FAQs relevantes a recuperar
KB_MIN_SIMILARITY = 0.2  # Similaridade mínima para incluir no contexto

# ─── Constantes do Banco ─────────────────────────────────────────────────────
BANK_NAME = "Banco PôneIU"
ASSISTANT_NAME = "Yoshi"

# ─── Dados mockados do cliente (simula banco de dados) ───────────────────────
MOCK_CLIENTES = {
    "12345": {
        "nome": "Ana Lima",
        "cpf": "***.***.***-**",
        "segmento": "Prime",
        "renda_mensal": 8500.00,
        "tempo_relacionamento_anos": 4,
        "score_interno": 780,
        "historico_pagamentos": "Excelente",
    },
    "67890": {
        "nome": "Roberto Ferreira",
        "cpf": "***.***.***-**",
        "segmento": "Standard",
        "renda_mensal": 3200.00,
        "tempo_relacionamento_anos": 1,
        "score_interno": 620,
        "historico_pagamentos": "Regular",
    },
}

# Cliente padrão para demonstração
DEFAULT_CLIENTE_ID = "12345"