# Recuperação Vetorial e Bancos de Dados Vetoriais (Vector DBs)

Modelos paramétricos são limitados ao conhecimento comprimido em seus pesos durante o pré-treinamento. Em estruturas bancárias onde normas legais e apetite a risco sofrem *shifts* constantes, depender apenas do modelo fundacional é inaceitável. O RAG (*Retrieval-Augmented Generation*) resolve isso ao introduzir um mecanismo de atenção sobre dados externos e dinâmicos.

## O Espaço Latente e a Matemática dos Embeddings

Textos não estruturados (ex: normativas de crédito) são extraídos e processados. O modelo neural (como o `sentence-transformers`) comprime a semântica desses textos em vetores densos dentro de um espaço topológico multimensional.

A inferência ocorre quando a requisição do usuário é projetada nesse mesmo espaço latente. A distância geométrica determina a relevância semântica. A busca vetorial ocorre pela similaridade de cosseno:

$$
\text{sim}(q, d) = \frac{\mathbf{q} \cdot \mathbf{d}}{\|\mathbf{q}\| \|\mathbf{d}\|}
$$

## A Transição para Vector Databases (ChromaDB)

Manter vetores em memória RAM utilizando arrays (`numpy`) é viável apenas para protótipos acadêmicos. Quando a massa documental cresce (centenas de PDFs, milhares de *chunks*), a busca linear se torna um gargalo computacional gravíssimo ($O(N)$) e a perda de dados em reinicializações é inaceitável.

No ecossistema deste projeto, empregamos o **ChromaDB** como nosso *Vector Database* persistente. 

### Benefícios do Vector DB na Arquitetura:
1. **Índices de Busca Aproximada (ANN - Approximate Nearest Neighbors):** Bancos como o Chroma implementam algoritmos avançados como o **HNSW** (Hierarchical Navigable Small World). Isso permite que a busca por vetores similares ocorra em tempo logarítmico $(O(\log N))$, viabilizando consultas em frações de segundo mesmo com milhões de documentos indexados.
2. **Persistência em Disco:** Os embeddings e metadados são salvos no armazenamento não volátil. Reiniciar o agente não exige o recálculo custoso (em GPU/CPU) das matrizes numéricas.
3. **Filtragem por Metadados:** Juntamente com a similaridade geométrica, o banco permite filtros SQL-like (ex: `where={"source": "politica_credito_2026.pdf"}`), focando a busca do LLM apenas nos documentos estritamente necessários para aquela sessão.

## Estratégias de Chunking e Overlap

Para evitar a diluição semântica ao empacotar grandes textos na janela de contexto (*Context Window*), aplicamos particionamento temporal (*Chunking*). 

Um corte determinístico pelo tamanho do texto pode separar relações de causalidade críticas. Para mitigar isso, utilizamos a técnica de *Overlap* (sobreposição contínua). Se um *chunk* possui 500 caracteres com 100 de *overlap*, o final de um bloco repete o início do próximo, garantindo que condicionais de negócio mantenham sua integridade topológica antes de serem injetadas no banco de dados.
