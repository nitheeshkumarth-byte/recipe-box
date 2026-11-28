# Recipe Box search module

Start Recipe Box from the checkout root in one PowerShell window. This uses the checkout's existing local SQLite database and photo uploads.

```powershell
.\.venv\Scripts\python.exe -B search-module/integrations/recipe_box_searchbar.py --checkout . --local --port 8891 --search-origin http://127.0.0.1:8876
```

Start the search adapter in a second window. Use a separate virtual environment for the search backend.

```powershell
Set-Location search-module
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B api.py --port 8876 --recipe-box-url http://127.0.0.1:8891
```

Open http://127.0.0.1:8891 and use the existing search bar. The adapter uses the public catalog from this checkout, refreshes every five minutes, and falls back to local search if a query-planning provider is unavailable. The module stores its own snapshot, index, and model cache in `search-module/data/`.

This local install is configured for BGE Small and Gemini. Set GEMINI_API_KEY in the module's ignored .env or the backend process environment to enable Gemini on restart. The source template defaults to MiniLM and local retrieval for fresh installs.

The Dockerfile packages the same search backend for deployed public HTTPS Recipe Box origins. For this local Windows checkout, use the two loopback processes above. The native search bar expects the adapter on the same host.
