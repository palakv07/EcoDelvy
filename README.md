##  Overview

Fleet Route Optimizer is a comprehensive web-based application for solving complex vehicle routing problems with constraints including:

- **Vehicle Capacity**: Each vehicle has a maximum load capacity
- **Time Windows**: Deliveries must be made within specific time slots
- **Fleet Optimization**: Minimize number of vehicles while maximizing utilization
- **Real Distance Matrix**: Uses actual travel distances and times (morning/afternoon/evening traffic)
- **Dynamic Service Time**: Calculated based on delivery size (10 min + 2 min per unit)


##  Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+ (for Web UI)
- (Optional) Gurobi license for Gurobi solver

### Installation

1. **Clone the repository**:
```bash
git clone <repository-url>
cd solver
```

2. **Create virtual environment**:
```bash
python -m venv venv
# Windows
.\venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
# Optional Gurobi engine:
pip install -r requirements-gurobi.txt
# To run tests:
pip install -r requirements-dev.txt
```

4. **Configure environment** (optional):
```bash
cp .env.example .env
# Edit .env with your settings (API_TITLE, PORT, DEFAULT_SOLVER, etc.)
```

5. **Run the API server**:
```bash
# Recommended: New modular architecture
python -m src.app

# Alternative: Using uvicorn directly
uvicorn src.app:app --port 8000 --reload
```

6. **Run the Web UI** (separate terminal):
```bash
cd webui
npm ci
npm start
```

7. **Access the application**:
- Web UI: http://localhost:3000
- API Docs (Swagger): http://localhost:8000/docs
- API Docs (ReDoc): http://localhost:8000/redoc

8. **(Optional) Enable API Authentication**:
```bash
# Edit .env file and set API_KEY
API_KEY=your-secret-key-here

# Restart API server
```

## 📚 API Endpoints

| Endpoint | Auth | Description |
|---|---|---|
| `GET /health` | no | `ready` or `busy` |
| `GET /config` | no | Installed solvers, whether a key is required |
| `POST /solve` | yes | Solve a problem file |
| `POST /solve-stream` | yes | Same, as Server-Sent Events: `log`, then `result` or `error` |
| `GET /results` | yes | Latest 50 saved runs |
| `GET` / `DELETE /results/{id}` | yes | Open or delete a run |
| `GET /examples/{name}` | no | One example, e.g. `CVRPTW_SMALL.json` |
| `GET /download-examples` | no | All examples as a ZIP |

A successful response holds `id`, `status`, `date`, `solver`, `distance_source`
(`osrm`, `mixed` or `estimated`), `summary`, `routes[].stops[]` and `dropped_customers`.
Errors: 422 invalid file, 400 unknown or missing solver, 503 solver busy.

Time windows limit when unloading may **start**. Unloading takes 10 min + 2 min per unit.
Each vehicle must be back at the depot before its shift ends.


## ⚙️ Configuration

Configuration is managed through environment variables (`.env` file) or `src/config/settings.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | "Fleet Route Optimizer API" | Application name |
| `API_HOST` | 127.0.0.1 | API server host |
| `API_PORT` | 8000 | API server port |
| `DEBUG` | false | Debug mode |
| `API_KEY` | (empty) | API authentication key (optional) |
| `DEFAULT_SOLVER` | ortools | Default solver (ortools/gurobi) |
| `ORTOOLS_VEHICLE_PENALTY` | 100000.0 | OR-Tools vehicle penalty weight |
| `GUROBI_VEHICLE_PENALTY` | 1000.0 | Gurobi vehicle penalty weight |
| `DISTANCE_CACHE_DB` | distance_cache.db | SQLite database path |
| `OSRM_BASE_URL` | http://router.project-osrm.org | OSRM API base URL |
| `LOG_LEVEL` | INFO | Logging level |
| `CORS_ORIGINS` | localhost:3000 | Allowed web origins |
| `RESULTS_DIR` | results | Saved solutions |


## 📦 Dependencies

### Core Dependencies

- **FastAPI** (0.121.0+): Modern web framework
- **Pydantic** (2.0+): Data validation and settings
- **pydantic-settings** (2.0+): Environment-based configuration
- **OR-Tools** (9.7+): Constraint programming solver
- **Gurobi** (11.0+): Commercial optimization solver (optional)
- **python-dotenv** (1.0+): Environment variable management
- **uvicorn**: ASGI server

### Development Dependencies

All dependencies are listed in `requirements.txt`. Install with:

```bash
pip install -r requirements.txt
```

## 🐳 Docker Deployment

```bash
# Build and run with Docker Compose
cd docker
docker-compose up --build

# Access services
# API: http://localhost:8000
# Web UI: http://localhost:3000
```
