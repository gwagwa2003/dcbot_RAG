# dcbot-rag

Discord bot that performs retrieval-augmented generation over user-uploaded files. See `AGENTS.md` for the full implementation blueprint.

## Development

1. Create the environment with uv (Python 3.11+):
   ```powershell
   uv venv --python 3.11
   .\.venv\Scripts\Activate.ps1
   uv pip install -e .
   ```
2. Copy `.env.example` to `.env` and fill in secrets (`DISCORD_TOKEN`, `GEMINI_API_KEY`).
   - Optionally set `GUILD_IDS` to a comma-separated list of guild IDs to sync slash commands instantly for those servers.
3. Run locally:
   ```powershell
   uv run python -m bot.main
   ```

## Status

Implementation in progress.
