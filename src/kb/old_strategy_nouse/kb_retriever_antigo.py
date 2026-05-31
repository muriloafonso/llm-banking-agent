"""
kb/kb_retriever.py — Recuperador de Knowledge Base por Similaridade

PAPEL NO SISTEMA:
    Dada uma query do cliente, encontra os FAQs mais relevantes
    usando similaridade semântica (não apenas palavras-chave).
    
    Exemplo:
        Query: "quero aumentar o teto do meu crédito"
        → Encontra FAQ sobre "aumento de limite" mesmo sem
          a palavra exata "aumento de limite"

COMO FUNCIONA (Pipeline RAG):
    1. Na inicialização: gera embeddings para todos os FAQs
    2. A cada query: gera embedding da query
    3. Calcula similaridade cosseno entre query e todos os FAQs
    4. Retorna os Top-K mais similares acima do limiar mínimo

FALLBACK SEM MODELO:
    Se sentence-transformers não estiver disponível,
    usa TF-IDF simples como fallback (sem embeddings neurais).
    Isso garante que o projeto funcione mesmo sem GPU/recursos.
"""

import numpy as np
from typing import Optional
from src.kb.faq_data import FAQ_BANCO
from src.config import KB_TOP_K, KB_MIN_SIMILARITY


"""
kb/kb_retriever.py — Recuperador de Knowledge Base por Similaridade
"""

import numpy as np
from typing import Optional
from src.kb.faq_data import FAQ_BANCO
from src.config import KB_TOP_K, KB_MIN_SIMILARITY


class KBRetriever:
    def __init__(self):
        self.faqs = FAQ_BANCO
        self.use_neural = False
        self.model = None
        self.faq_embeddings = None
        
        self._initialize_retriever()

    def _initialize_retriever(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
            print("🔄 Carregando modelo de embeddings...")
            self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            texts = [f"{faq['pergunta']} {faq['resposta']}" for faq in self.faqs]
            self.faq_embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            self.use_neural = True
            print("✅ Modelo de embeddings carregado com sucesso!")
            
        except ImportError:
            print("⚠️ sentence-transformers não encontrado. Usando busca por palavras-chave como fallback.\n   Para melhor qualidade: pip install sentence-transformers")
            self.use_neural = False

    def retrieve(self, query: str, top_k: int = KB_TOP_K, min_similarity: float = KB_MIN_SIMILARITY) -> list[dict]:
        if self.use_neural:
            return self._neural_retrieve(query, top_k, min_similarity)
        else:
            return self._keyword_retrieve(query, top_k)

    def _neural_retrieve(self, query: str, top_k: int, min_similarity: float) -> list[dict]:
        query_embedding = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
        similarities = np.dot(self.faq_embeddings, query_embedding)
        ranked_indices = np.argsort(similarities)[::-1]
        
        results = []
        for idx in ranked_indices[:top_k]:
            score = float(similarities[idx])
            if score >= min_similarity:
                results.append({**self.faqs[idx], "similarity_score": round(score, 3)})
        
        return results

    def _keyword_retrieve(self, query: str, top_k: int) -> list[dict]:
        query_words = set(query.lower().split())
        scored = []
        
        for faq in self.faqs:
            faq_text = f"{faq['pergunta']} {faq['resposta']} {' '.join(faq['tags'])}".lower()
            faq_words = set(faq_text.split())
            intersection = len(query_words & faq_words)
            
            if intersection > 0:
                score = intersection / len(query_words | faq_words)
                scored.append({**faq, "similarity_score": round(score, 3)})
        
        scored.sort(key=lambda x: x["similarity_score"], reverse=True)
        return scored[:top_k]

    def format_for_prompt(self, faqs: list[dict]) -> str:
        if not faqs:
            return "Nenhum FAQ relevante encontrado na base de conhecimento."
        
        lines = ["📚 INFORMAÇÕES RELEVANTES DA BASE DE CONHECIMENTO:", "-" * 50]
        
        for i, faq in enumerate(faqs, 1):
            score = faq.get("similarity_score", 0)
            lines.append(f"\n[FAQ {i}] Categoria: {faq['categoria'].upper()}")
            lines.append(f"Pergunta: {faq['pergunta']}")
            lines.append(f"Resposta: {faq['resposta']}")
            lines.append(f"(Relevância: {score:.0%})")
        
        return "\n".join(lines)