BARCELONA METRO SHORTEST PATH FINDER - BIC10103

Requirements:
- Python 3.10 or later
- No third-party packages; the application uses the Python standard library.
- Internet connection for Google Fonts (optional; fallback fonts are provided).

Run locally on Windows PowerShell:
1. Open PowerShell in this folder.
2. Run: python app.py
3. Open: http://127.0.0.1:5000

Railway deployment:
- The Procfile starts the app with: python app.py
- The server listens on 0.0.0.0 and uses Railway's PORT environment variable.
- No pip packages are required.

The website uses the Dijkstra implementation in barcelona_metro_analysis.py.
The 12-station topology and 17 edges match the project report. Travel-time and
distance weights are academic assumptions, not live or verified passenger journey times.
