"""
kb/document_rag.py — RAG Avançado com Vector DB (ChromaDB)

PAPEL NO SISTEMA:
    Lê documentos, realiza o chunking e os indexa em um Banco de Dados Vetorial.
    O ChromaDB cuida da persistência no disco e da busca de similaridade otimizada
    (usando algoritmos como HNSW em vez de busca linear).

CONCEITOS APLICADOS:
    1. Vector Database: Armazenamento nativo para tensores/embeddings.
    2. Persistência: O banco sobrevive a reinicializações do sistema.
    3. Metadados: Permite filtrar chunks pela origem do documento.
"""

import os
import chromadb
from chromadb.utils import embedding_functions

class DocumentRAG:
    """
    Implementação de RAG baseada em documentos utilizando ChromaDB para persistência.
    """

    def __init__(
        self, 
        db_path: str = "./chroma_db", 
        collection_name: str = "politicas_banco",
        chunk_size: int = 500, 
        chunk_overlap: int = 100
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        print("[RAG] Conectando ao Vector DB (ChromaDB)...")
        # Cria um cliente persistente que salvará os dados na pasta "./chroma_db"
        self.chroma_client = chromadb.PersistentClient(path=db_path)
        
        # Define a função de embedding neural (Multilíngue)
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="paraphrase-multilingual-MiniLM-L12-v2"
        )
        
        # Obtém ou cria a 'tabela' (collection) no banco vetorial
        self.collection = self.chroma_client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"} # Otimiza para similaridade de cosseno
        )
        
        print(f"[RAG] Vector DB pronto! Documentos indexados atualmente: {self.collection.count()}")

    def load_and_chunk_file(self, filepath: str) -> None:
        """
        Lê um arquivo TXT, realiza o chunking e insere no Vector DB.
        Se o arquivo já foi indexado, pula o processo para economizar tempo.
        """
        if not os.path.exists(filepath):
            print(f"[RAG] Arquivo não encontrado: {filepath}")
            return

        # Verifica se o arquivo já está no banco usando Metadados
        arquivos_existentes = self.collection.get(
            where={"source": filepath},
            limit=1
        )
        
        if arquivos_existentes and len(arquivos_existentes['ids']) > 0:
            print(f"[RAG] O arquivo '{filepath}' já está indexado no Vector DB. Pulando processamento.")
            return

        # Lógica de Chunking
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk.strip())
            start += (self.chunk_size - self.chunk_overlap)

        print(f"[RAG] Arquivo novo! Dividido em {len(chunks)} chunks.")
        print(f"[RAG] Gerando Embeddings e indexando no Vector DB...")
        
        # Prepara os IDs e Metadados para inserção no banco
        ids = [f"{filepath}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [{"source": filepath, "chunk_index": i} for i in range(len(chunks))]
        
        # Insere em lote no ChromaDB (gera os embeddings automaticamente)
        self.collection.add(
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )
        print("[RAG] Indexação concluída com sucesso!")

    def retrieve(self, query: str, top_k: int = 3) -> list[str]:
        """
        Consulta o Vector DB para encontrar os chunks mais semanticamente similares à query.
        """
        if self.collection.count() == 0:
            return ["Nenhum documento indexado na base do RAG."]

        # O ChromaDB faz a magia: converte a query, busca e ordena por similaridade
        resultados = self.collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        # O Chroma retorna uma lista de listas para 'documents'
        chunks_recuperados = resultados['documents'][0]
        
        return chunks_recuperados

    def format_for_prompt(self, chunks_recuperados: list[str]) -> str:
        """Formata os pedaços de texto recuperados para injetar no Orquestrador."""
        if not chunks_recuperados or "Nenhum documento" in chunks_recuperados[0]:
            return ""
            
        contexto = "CONTEXTO EXTRAÍDO DO VECTOR DB (POLÍTICAS DO BANCO):\n"
        contexto += "-" * 50 + "\n"
        for i, chunk in enumerate(chunks_recuperados, 1):
            contexto += f"[Trecho {i}] {chunk}\n\n"
        contexto += "-" * 50
        
        return contexto