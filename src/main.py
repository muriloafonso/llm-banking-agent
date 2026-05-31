"""
main.py — Ponto de Entrada do Agente Bancário

PAPEL NO SISTEMA:
    Coordena todo o pipeline conversacional:
    1. Interface com o usuário (terminal)
    2. Gerencia a sessão do cliente
    3. Orquestra os componentes em sequência
    4. Exibe feedback visual do processamento

FLUXO PRINCIPAL:
    mensagem → guardrail_in → memória → KB → orchestrator → 
    response_agent → guardrail_out → salva_memória → exibe

EXECUÇÃO:
    python src/main.py (para testar cliente DEFAULT)
    python src/main.py --cliente 67890   (para testar cliente 67890)
"""

import asyncio
import argparse
import sys
import os
import time

# Adiciona o diretório raiz ao path para imports absolutos
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import MOCK_CLIENTES, DEFAULT_CLIENTE_ID, BANK_NAME, ASSISTANT_NAME
from src.memory.conversation_memory import ConversationMemory
from src.guardrails.content_filter import ContentFilter
from src.kb.document_rag import DocumentRAG
from src.agent.orchestrator import Orchestrator
from src.agent.response_agent import ResponseAgent


# ─── Interface Visual ─────────────────────────────────────────────────────────

def print_header(cliente: dict, cliente_id: str) -> None:
    """Exibe o cabeçalho do sistema."""
    print("\n" + "═" * 55)
    print(f"  {BANK_NAME} — Atendimento Virtual")
    print("═" * 55)
    print(f"  Cliente: {cliente.get('nome', 'Cliente')} (ID: {cliente_id})")
    print(f"  Segmento: {cliente.get('segmento', 'Standard')}")
    print(f"  Assistente: {ASSISTANT_NAME}")
    print("─" * 55)
    print("  Digite 'sair' para encerrar | 'limpar' para nova sessão")
    print("═" * 55 + "\n")


def print_thinking(step: str) -> None:
    """Exibe indicador de progresso."""
    print(f"  \033[90m{step}\033[0m")  # Cinza


def print_assistant(text: str) -> None:
    """Exibe a resposta do assistente."""
    print(f"\n\033[94m{ASSISTANT_NAME}:\033[0m {text}\n")
    print("─" * 55)


def print_blocked(reason: str) -> None:
    """Exibe aviso de conteúdo bloqueado (modo debug)."""
    print(f"  \033[93m[Guardrail ativado: {reason}]\033[0m")


# ─── Função Principal Async ───────────────────────────────────────────────────

async def processar_mensagem(
    mensagem: str,
    cliente_id: str,
    memoria: ConversationMemory,
    filtro: ContentFilter,
    rag: DocumentRAG,
    orchestrator: Orchestrator,
    response_agent: ResponseAgent,
) -> str:
    """Pipeline completo de processamento de uma mensagem."""
    
    # ── Etapa 1: Guardrail de entrada ─────────────────────────────────────
    print_thinking(" Verificando guardrails de entrada...")
    resultado_filtro = filtro.check_input(mensagem)
    
    if not resultado_filtro.is_safe:
        print_blocked(resultado_filtro.reason)
        return filtro.get_refusal_message(resultado_filtro.category)
    
    # ── Etapa 2: Carregar memória ─────────────────────────────────────────
    print_thinking(
        f" Carregando memória ({memoria.turn_count()} turnos anteriores)..."
    )
    historico = memoria.get_history()
    historico_texto = memoria.get_history_as_text()
    
    # ── Etapa 3: Buscar na Base de Conhecimento (RAG) ─────────────────────
    print_thinking(" Buscando contexto em documentos oficiais (RAG)...")
    chunks_relevantes = rag.retrieve(mensagem)
    kb_contexto = rag.format_for_prompt(chunks_relevantes)
    
    if chunks_relevantes and "Nenhum documento" not in chunks_relevantes[0]:
        print_thinking(
            f"     ↳ {len(chunks_relevantes)} trechos de documentos relevantes encontrados"
        )
    
    # ── Etapa 4: Pipeline Multi-LLM ───────────────────────────────────────
    print_thinking(" Consultando ferramentas bancárias (saldo, limite, cartão)...")
    print_thinking(" Iniciando análise multi-LLM (Gemini)...")
    
    inicio = time.time()
    decisao = await orchestrator.analyze(
        mensagem_cliente=mensagem,
        cliente_id=cliente_id,
        historico_texto=historico_texto,
        kb_contexto=kb_contexto,
    )
    latencia = time.time() - inicio
    
    print_thinking(
        f" Decisão: {decisao.get('decisao')} "
        f"(confiança: {decisao.get('confianca', 0):.0%}) "
        f"[{latencia:.1f}s]"
    )
    
    # ── Etapa 5: Formatar resposta ────────────────────────────────────────
    print_thinking(" Formatando resposta...")
    
    cliente = MOCK_CLIENTES.get(cliente_id, {"nome": "Cliente"})
    nome_cliente = cliente.get("nome", "Cliente").split()[0]
    
    resposta = response_agent.format_response(
        decisao=decisao,
        nome_cliente=nome_cliente,
        mensagem_original=mensagem,
        historico=historico,
    )
    
    # ── Etapa 6: Guardrail de saída ───────────────────────────────────────
    resultado_saida = filtro.check_output(resposta)
    
    if not resultado_saida.is_safe:
        print_blocked(f"Saída bloqueada: {resultado_saida.reason}. Usando fallback.")
        resposta = (
            f"Olá, {nome_cliente}! Analisei seu pedido e nossa equipe "
            "entrará em contato em breve com os detalhes. "
            "Posso ajudá-lo com mais alguma coisa?"
        )
    
    # ── Etapa 7: Salvar na memória ────────────────────────────────────────
    memoria.add_user_message(mensagem)
    memoria.add_assistant_message(resposta)
    
    print_thinking(
        f" Memória atualizada ({memoria.turn_count()} turnos)"
    )
    
    return resposta


# ─── Loop Principal ───────────────────────────────────────────────────────────

async def main(cliente_id: str = DEFAULT_CLIENTE_ID) -> None:
    """Loop principal do chat bancário."""
    # Valida cliente
    if cliente_id not in MOCK_CLIENTES:
        print(f"  Cliente {cliente_id} não encontrado. Usando ID padrão.")
        cliente_id = DEFAULT_CLIENTE_ID
    
    cliente = MOCK_CLIENTES[cliente_id]
    
    # ── Inicializa componentes ────────────────────────────────────────────
    print("\n Inicializando sistema...")
    
    memoria = ConversationMemory(max_turns=5)
    filtro = ContentFilter()
    
    # Substituindo KBRetriever pelo novo DocumentRAG
    rag = DocumentRAG()
    # Carrega e faz o chunking do documento de políticas de crédito. 
    # Para testar, crie um arquivo "politica_credito.txt" na raiz do seu projeto.
    rag.load_and_chunk_file("politica_credito.txt")
    
    orchestrator = Orchestrator()
    response_agent = ResponseAgent()
    
    print(" Sistema pronto!\n")
    
    # ── Exibe cabeçalho ───────────────────────────────────────────────────
    print_header(cliente, cliente_id)
    
    # ── Loop de conversação ───────────────────────────────────────────────
    while True:
        try:
            # Lê entrada do usuário
            mensagem = input("Você: ").strip()
            
            if not mensagem:
                continue
                
            if mensagem.lower() in {"sair", "exit", "quit"}:
                print(f"\n Sessão encerrada. Até logo, {cliente['nome'].split()[0]}!")
                break
                
            if mensagem.lower() == "limpar":
                memoria.clear()
                print(" Memória da sessão limpa. Começando nova conversa.\n")
                continue
                
            if mensagem.lower() == "status":
                print(f"\n Status da sessão:")
                print(f"   Memória: {memoria}")
                print(f"   Cliente: {cliente['nome']} ({cliente_id})\n")
                continue
            
            print()
            
            # Processa a mensagem passando o componente RAG
            resposta = await processar_mensagem(
                mensagem=mensagem,
                cliente_id=cliente_id,
                memoria=memoria,
                filtro=filtro,
                rag=rag,
                orchestrator=orchestrator,
                response_agent=response_agent,
            )
            
            # Exibe a resposta
            print_assistant(resposta)
            
        except KeyboardInterrupt:
            print("\n\n Sessão interrompida. Até logo!")
            break
        except Exception as e:
            print(f"\n Erro inesperado: {e}")
            print("Por favor, tente novamente.\n")


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Agente Bancário com Multi-LLM, Gemini e RAG de Documentos"
    )
    parser.add_argument(
        "--cliente",
        type=str,
        default=DEFAULT_CLIENTE_ID,
        help=f"ID do cliente (disponíveis: {', '.join(MOCK_CLIENTES.keys())})",
    )
    
    args = parser.parse_args()
    
    # Verifica API key do Gemini
    if not os.getenv("GEMINI_API_KEY"):
        print(" ERRO: Variável GEMINI_API_KEY não configurada!")
        sys.exit(1)
    
    asyncio.run(main(cliente_id=args.cliente))