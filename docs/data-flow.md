# Data Flow

## Feature 1: Sample Matching

### Phase A — Indexing (one-time setup)

```
Windows Filesystem
  D:/Ableton/Factory Packs/**/*.{wav,aif,aiff}
  C:/Users/Cullan/Documents/Ableton/User Library/Samples/**/*.wav
           |
           v
  sample-indexer / scanner.py
  - Recursively walks all paths
  - Filters by audio file extension
  - Yields SampleFile(path, source, pack, category)
           |
           v  (batches of 32 files)
  sample-indexer / embedder.py
  - Loads audio with librosa (48kHz mono)
  - Calls CLAP: get_audio_embedding_from_filelist()
  - Returns np.ndarray shape (32, 512)
           |
           v
  sample-indexer / store.py
  - Generates deterministic UUID from file path
  - Upserts PointStruct(id, vector, payload) to Qdrant
  - payload: {path, source, pack, category}
           |
           v
  Qdrant collection "samples"
  ~11,000 points, 512-dim cosine distance
```

### Phase B — Query (real-time)

```
User drops kick.wav onto WPF app
           |
           v
  SampleSearchView.xaml.cs (code-behind)
  - Handles DragDrop event
  - Calls ViewModel.SearchWithFileCommand.ExecuteAsync(filePath)
           |
           v
  SampleSearchViewModel.cs
  - Calls SampleApiClient.SearchAsync(filePath)
  - POST multipart/form-data -> http://localhost:8000/search
           |
           v
  sample-api / router.py
  - Saves upload to temp file
  - Calls search.py
           |
           v
  sample-api / search.py
  - embedder.embed_file(tmp_path) -> 512-dim vector
  - qdrant_client.search("samples", query_vector, limit=20)
  - Applies score_threshold filter
           |
           v
  Qdrant
  - Cosine similarity search over 11,000 vectors
  - Returns top-20 hits with payload
           |
           v
  sample-api returns JSON:
  {
    "results": [
      {"path": "D:/Ableton/...", "score": 0.92, "pack": "Beat Tools", ...},
      ...
    ],
    "query_duration_ms": 45.2
  }
           |
           v
  SampleSearchViewModel
  - Populates ObservableCollection<SampleResult>
           |
           v
  WPF ListView shows ranked results
  Double-click -> Windows Explorer opens to that file
```

---

## Feature 2: Audio Effect Q&A

### Phase A — Knowledge seeding (one-time)

```
scripts/seed_knowledge.py
- Contains 30 hand-written documents about Ableton effects
- POST /teach for each document
           |
           v
  knowledge-api / router.py
  - Calls learner.teach(statement, qdrant, collection)
           |
           v
  knowledge-api / learner.py
  - Creates LlamaIndex Document(text=statement, metadata={source: "seed"})
  - VectorStoreIndex.from_documents([doc], storage_context)
  - LlamaIndex embeds with BAAI/bge-small-en-v1.5 (384-dim)
  - Chunks document (512 tokens, 50 overlap)
  - Upserts each chunk to Qdrant "knowledge" collection
```

### Phase B — Query (real-time)

```
User types: "How do I make a sample sound darker?"
           |
           v
  KnowledgeView.xaml (text box + Ask button)
  - Calls ViewModel.AskCommand.ExecuteAsync()
           |
           v
  KnowledgeViewModel.cs
  - Calls KnowledgeApiClient.AskAsync(question)
  - POST http://localhost:8001/ask
  - body: {"question": "How do I make a sample sound darker?"}
           |
           v
  knowledge-api / router.py -> rag.ask(question, query_engine)
           |
           v
  knowledge-api / rag.py
  - query_engine.query(question)
    -> LlamaIndex embeds question with BAAI/bge-small-en-v1.5
    -> Qdrant similarity search over "knowledge" collection
    -> Returns top-4 relevant chunks (e.g., EQ Eight doc, Auto Filter doc)
    -> Constructs prompt:
         System: "You are an Ableton production assistant..."
         Context: [4 retrieved chunks]
         Question: "How do I make a sample sound darker?"
    -> Calls Ollama llama3.2:3b
    -> LLM generates answer
           |
           v
  knowledge-api returns JSON:
  {
    "answer": "To make a sample sound darker, use EQ Eight to reduce the high-shelf...",
    "sources": [
      {"text": "EQ Eight is Ableton's parametric equaliser...", "source": "seed"},
      ...
    ]
  }
           |
           v
  KnowledgeViewModel
  - Sets Answer property -> WPF TextBlock displays it
  - Populates Sources collection -> collapsible Expander shows chunks
```

---

## Feature 3: Human-in-the-Loop Teaching

```
User types: "Using EQ Eight with highs at 0 significantly dampens the sound."
           |
           v
  TeachView.xaml (text area + Teach button)
  - Calls ViewModel.TeachCommand.ExecuteAsync()
           |
           v
  TeachViewModel.cs
  - Calls KnowledgeApiClient.TeachAsync(statement)
  - POST http://localhost:8001/teach
  - body: {"statement": "Using EQ Eight with highs at 0..."}
           |
           v
  knowledge-api / router.py -> learner.teach(statement, qdrant, collection)
           |
           v
  knowledge-api / learner.py
  - Creates Document(text=statement, metadata={source: "user", taught_at: "..."})
  - Embeds and upserts to Qdrant "knowledge" collection
           |
           v
  Qdrant "knowledge" collection now contains the user's fact.
  All future /ask queries can retrieve it as context.
           |
           v
  TeachViewModel sets StatusMessage: "Knowledge stored."
  Statement text box is cleared.
```
