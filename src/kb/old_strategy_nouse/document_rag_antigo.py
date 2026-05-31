"""
kb/document_rag.py — RAG Avançado com Processamento de Documentos e Chunking

PAPEL NO SISTEMA:
    Lê um documento de texto longo (ex: Política de Crédito em TXT),
    quebra esse texto em pedaços menores (Chunks) com sobreposição (Overlap),
    gera embeddings para cada pedaço e realiza a busca semântica.

CONCEITOS APLICADOS AQUI:
    1. Parsing: Extração de texto.
    2. Chunking: Dividir o texto (ex: 500 caracteres) para caber no contexto do LLM.
    3. Overlap: Manter uma interseção entre chunks para não perder o contexto
       se uma frase for cortada no meio.
    4. Vector Search: Busca via Similaridade de Cosseno.
"""

import os
import numpy as np

class DocumentRAG:
    """
    Implementação de RAG baseada em documentos de texto bruto.
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.chunks = []
        self.embeddings = None
        self.model = None
        
        self._load_model()

    def _load_model(self) -> None:
        """Carrega o modelo de embeddings open-source."""
        try:
            from sentence_transformers import SentenceTransformer
            print("[RAG] Carregando modelo de embeddings neural...")
            self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            print("[RAG] Modelo carregado!")
        except ImportError:
            raise ImportError(
                "Para usar o DocumentRAG, instale a biblioteca: "
                "pip install sentence-transformers"
            )

    def load_and_chunk_file(self, filepath: str) -> None:
        """
        Lê um arquivo TXT, realiza o chunking e gera os embeddings.
        """
        if not os.path.exists(filepath):
            print(f"⚠️  [RAG] Arquivo não encontrado: {filepath}")
            return

        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()

        # Estratégia de Chunking com Overlap
        self.chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            chunk = text[start:end]
            self.chunks.append(chunk.strip())
            # Avança subtraindo o overlap para criar a sobreposição
            start += (self.chunk_size - self.chunk_overlap)

        print(f"📄 [RAG] Documento dividido em {len(self.chunks)} chunks.")
        
        # Gera os embeddings de todos os chunks de uma vez
        print("🧠 [RAG] Gerando espaço vetorial (Embeddings)...")
        self.embeddings = self.model.encode(
            self.chunks, 
            normalize_embeddings=True,
            show_progress_bar=False
        )

    def retrieve(self, query: str, top_k: int = 3) -> list[str]:
        """
        Transforma a pergunta do cliente em embedding e busca os chunks mais próximos.
        """
        if not self.chunks or self.embeddings is None:
            return ["Nenhum documento indexado na base do RAG."]

        # Embedding da pergunta
        query_embedding = self.model.encode(
            [query], 
            normalize_embeddings=True,
            show_progress_bar=False
        )[0]
        
        # Produto escalar (Cosine Similarity)
        similarities = np.dot(self.embeddings, query_embedding)
        
        # Pega os índices dos Top K maiores scores
        ranked_indices = np.argsort(similarities)[::-1]
        
        resultados = []
        for idx in ranked_indices[:top_k]:
            resultados.append(self.chunks[idx])
            
        return resultados

    def format_for_prompt(self, chunks_recuperados: list[str]) -> str:
        """Formata os pedaços de texto recuperados para injetar no Orquestrador."""
        if not chunks_recuperados:
            return ""
            
        contexto = "📚 CONTEXTO EXTRAÍDO DOS MANUAIS DO BANCO (RAG):\n"
        contexto += "-" * 50 + "\n"
        for i, chunk in enumerate(chunks_recuperados, 1):
            contexto += f"[Trecho {i}] {chunk}\n\n"
        contexto += "-" * 50
        
        return contexto