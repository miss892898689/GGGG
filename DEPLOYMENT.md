# Unified Deployment Guide

This project supports a unified deployment architecture where both the React Frontend and Python Backend are served through a single port (default: 8000). This eliminates the need for managing separate ports and cross-origin issues during deployment.

## Architecture

- **Single Port (8000)**: Serves both static assets and API endpoints.
- **Frontend**: React application built with Vite (output in `frontend/dist`).
- **Backend**: Python `http.server` handling API requests and serving static files.
- **Routing**:
  - `/api/*` -> Handled by Python Backend logic.
  - `/*` -> Served from `frontend/dist`.
  - SPA Fallback -> Unknown routes return `index.html` to support client-side routing.

## Prerequisites

- Python 3.8+
- Node.js & npm

## Quick Start (Recommended)

Use the provided startup script which handles building and running automatically:

```bash
# Windows
python start_app.py

# Linux/Mac
python3 start_app.py
```

The script will:
1. Check if frontend build exists. If not, it runs `npm install` and `npm run build`.
2. Start the Python backend server on port 8000 (or next available).
3. Open your default browser to `http://localhost:8000`.

## Manual Deployment Steps

1. **Build Frontend**:
   ```bash
   cd frontend
   npm install
   npm run build
   ```
   This generates the production assets in `frontend/dist`.

2. **Run Backend**:
   ```bash
   cd backend
   # Linux/Mac
   export PORT=8000
   python server.py
   
   # Windows (PowerShell)
   $env:PORT=8000
   python server.py
   ```

## Hot Updates (Development)

For rapid development with hot module replacement (HMR), continue using the separate dev servers:

1. **Backend**: `python backend/server.py` (runs on 8000/8004)
2. **Frontend**: `cd frontend && npm run dev` (runs on 8001, proxies /api to backend)

For **deployment updates** (without restarting server):
- Run `npm run build` in `frontend/` directory.
- The running server will immediately serve the new files from disk.

## Port Conflict Resolution

- The server automatically detects if port 8000 is busy and will increment to 8001, 8002, etc.
- The startup script `start_app.py` displays the actual running port.
