# Recipe Box search module

Start Recipe Box from the checkout root in one PowerShell window. This uses the checkout's existing local SQLite database and photo uploads.

```powershell
.\.venv\Scripts\python.exe -B app.py --port 8891
```

Start the search adapter in a second window. Use a separate virtual environment for the search backend.

```powershell
Set-Location search-module
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B api.py --port 8876 --recipe-box-url http://127.0.0.1:8891
```

Open http://127.0.0.1:8891 and use the existing search bar. The local app defaults to the API on port 8876. If you change that address, set `RECIPE_SEARCH_ORIGIN` in Recipe Box’s environment. The same integration works through the Vite frontend via Recipe Box’s API. The module indexes the public catalog, refreshes it every five minutes, and stores its snapshot, index, and model files in `search-module/data/`.

This local install is configured for BGE Small and Gemini. Set GEMINI_API_KEY in the module's ignored .env or the backend process environment to enable Gemini on restart. The source template defaults to MiniLM and local retrieval for fresh installs.

Recipe Box uses literal search when the API is unavailable and for signed-in recipe collections. On Render, it uses literal search unless a companion search service is configured through `RECIPE_SEARCH_ORIGIN`. The API defaults to loopback access.
