# Discord File QA Bot Plan

## Objectives
- Build a Discord bot that answers questions using the files uploaded by each user.
- Provide predictable slash commands and per-user data isolation.
- Favor maintainable, locally runnable components with minimal external services.

## Commands & UX
- `/ask question:<string>` returns an answer grounded in the user's uploaded sources and includes inline citations.
- `/clear` purges the caller's files, embeddings, and metadata; reply confirms deletion.
- Bot acknowledges each successful file upload with a short status message after indexing, and warns when files are unsupported or above the size limit.
- Limit uploads to 10 MB per file; configurable via `MAX_FILE_SIZE_BYTES`.

## Ingestion Pipeline
- Download attachments to `data/<guild_id>/<user_id>/raw/<timestamp>_<filename>`.
- Supported formats: `.txt`, `.md`, `.pdf`, `.docx`, `.csv`, `.json`. Others return an informative error.
- Text extraction:
  - Plain text/Markdown: UTF-8 decode.
  - PDF: `pypdf` page extraction.
  - DOCX: `python-docx`.
  - CSV/JSON: `pandas` for normalization, then flatten to newline-delimited text.
- Normalise whitespace, then chunk with a token-aware splitter targeting ~800 token chunks with 200 token overlap (fallback to 3500-character chunks when tokeniser unavailable).
- Capture metadata (source path, page/section hints, timestamp, checksum) for citations and deduplication.

## Embeddings & Storage
- Embed chunks with `sentence-transformers` model `all-MiniLM-L6-v2` (downloaded once per environment).
- Persist embeddings in a per-user persistent `chromadb` collection; metadata keeps chunk text, source file, and span identifier.
- Maintain a lightweight SQLite registry (`data/index.db`) to map Discord IDs to their Chroma collection names and raw file paths.
- Implement `/clear` by dropping the relevant Chroma collection, deleting raw files, and pruning registry entries.

## Retrieval & Answering
- `/ask` embeds the question, retrieves top 4 chunks via cosine similarity, and assembles a prompt containing a concise system message plus the retrieved context snippets with citations.
- Default LLM backend: Google Gemini (`gemini-1.5-pro`) via `google-generativeai`; configurable via env vars to swap models or providers. Guardrails: refuse to answer when no supporting context is found.
- Post-process answer to append `[source_name#chunk_id]` style citations aligned with retrieved metadata.

## Configuration & Secrets
- `.env` (loaded by `python-dotenv`) holds `DISCORD_TOKEN`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `EMBEDDING_MODEL`, `MAX_FILE_SIZE_BYTES`, and `DATA_ROOT`.
- Runtime directory defaults to `data/` within the project; ensure it's git-ignored.
- Enable structured logging to stdout plus rotating file logs under `logs/`. Include trace IDs per command for observability.

## Development Setup (uv)
- `uv venv --python 3.11` to create `.venv`; activate with `.\\.venv\Scripts\Activate.ps1`.
- Dependencies managed through `pyproject.toml`; core packages: `discord.py`, `python-dotenv`, `sentence-transformers`, `chromadb`, `tiktoken`, `pypdf`, `python-docx`, `pandas`, `google-generativeai`.
- Install with `uv pip install -e .` (once `pyproject.toml` is defined).
- Run the bot via `uv run python -m bot.main`.
- Provide `tasks.py` or `make` alternative for lint/test (optional future enhancement).

## Implementation Checklist
- [ ] Scaffold `bot` package with config loader, Discord client, and command modules.
- [ ] Build ingestion service with parsers, chunker, and indexing hooks.
- [ ] Implement vector store wrapper around Chroma with per-user isolation.
- [ ] Wire `/ask` and `/clear` slash commands plus attachment listener.
- [ ] Add minimal unit tests for chunking logic and vector store interactions.
- [ ] Document operational steps in `README.md` (including environment variables and file limits).
