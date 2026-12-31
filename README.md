**Smarter routes. Fewer vehicles. Lower delivery costs.**

EcoDelvy is a web-based fleet optimization platform designed to solve complex Vehicle Routing Problems (VRP) with real-world constraints. It helps businesses plan efficient delivery routes, optimize fleet utilization, and make better logistics decisions using mathematical optimization and real-world travel data.

Instead of simply finding the shortest route, EcoDelvy considers vehicle capacities, delivery time windows, service durations, and depot shift limits to generate practical delivery plans.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB?logo=react)](https://react.dev/)
[![OR--Tools](https://img.shields.io/badge/Optimization-OR--Tools-4285F4)](https://developers.google.com/optimization)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

###  Key Features

| Feature | What it does |
|---|---|
|  Vehicle Capacity | Ensures vehicle loads stay within maximum capacity. |
|  Delivery Time Windows | Plans deliveries around customer availability. |
|  Fleet Optimization | Penalizes unnecessary vehicle usage while optimizing routes. |
|  Real-World Distance Matrix | Uses OSRM for actual road-distance and travel-time estimates. |
|  Traffic-Aware Profiles | Supports morning, afternoon, and evening travel profiles where configured by the distance provider. |
|  Dynamic Service Time | Calculates unloading time based on delivery quantity. |
|  Multiple Solvers | Supports Google OR-Tools and optional Gurobi integration. |
|  Optimization Results | Displays route summaries, stops, and dropped customers. |
|  Saved Runs | Stores and retrieves previous optimization results. |
|  API Authentication | Supports optional API-key protection. |

###  How Optimization Works

EcoDelvy considers multiple constraints when generating a delivery plan:

- **Vehicle capacity:** Each vehicle has a maximum load limit.
- **Time windows:** Delivery service must start within the customer's permitted time window.
- **Service duration:** Unloading time is calculated dynamically.
- **Shift duration:** Every vehicle must return to the depot before its shift ends.
- **Fleet utilization:** Optimization penalizes unnecessary vehicle usage.
---

## 🚀 Quick Start

Get EcoDelvy running locally in a few minutes.

### Prerequisites

Make sure you have installed:

- Python 3.10 or newer
- Node.js 18 or newer
- npm
- Git
- (Optional) Gurobi license for the Gurobi solver

### 1. Clone the Repository

```bash
git clone https://github.com/palakv07/EcoDelvy.git
cd EcoDelvy
```

### 2. Create a Python Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Backend Dependencies

```bash
pip install -r requirements.txt
```

Optional Gurobi dependencies:

```bash
pip install -r requirements-gurobi.txt
```

Development and testing dependencies:

```bash
pip install -r requirements-dev.txt
```

### 4. Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

On Windows PowerShell, you can also use:

```powershell
Copy-Item .env.example .env
```

Edit `.env` to configure the API, optimization solver, authentication, and other application settings.

### 5. Start the Backend API

Recommended:

```bash
python -m src.app
```

Alternatively, start using Uvicorn:

```bash
uvicorn src.app:app --host 127.0.0.1 --port 8000 --reload
```

The backend will be available at:

`http://localhost:8000`

### 6. Start the Web Interface

Open a second terminal:

```bash
cd webui
npm ci
npm start
```

The web interface will be available at:

`http://localhost:3000`

## 📡 API Documentation

EcoDelvy provides REST API endpoints for running optimization jobs, retrieving results, and accessing example problems.

### Available Endpoints

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| GET | `/health` | No | Check API readiness and busy status. |
| GET | `/config` | No | Retrieve installed solvers and authentication requirements. |
| POST | `/solve` | Yes | Solve a vehicle routing problem. |
| POST | `/solve-stream` | Yes | Stream optimization logs and results using Server-Sent Events. |
| GET | `/results` | Yes | Retrieve the latest 50 saved optimization runs. |
| GET | `/results/{id}` | Yes | Retrieve a specific saved run. |
| DELETE | `/results/{id}` | Yes | Delete a saved optimization run. |
| GET | `/examples/{name}` | No | Retrieve an example problem. |
| GET | `/download-examples` | No | Download all examples as a ZIP archive. |

**Note:** Authentication is optional at the application level. Protected endpoints require an API key when API authentication is enabled.

### Optimization Response

A successful optimization response includes:

- `id` — Unique optimization run identifier.
- `status` — Execution status.
- `date` — Run timestamp.
- `solver` — Solver used for optimization.
- `distance_source` — Distance calculation source (`osrm`, `mixed`, or `estimated`).
- `summary` — Overall optimization statistics.
- `routes[].stops[]` — Vehicle routes and their delivery stops.
- `dropped_customers` — Customers that could not be included in the solution.

### Error Responses

| HTTP Status | Meaning |
|---|---|
| `400` | Unknown or unavailable solver. |
| `422` | Invalid problem input or validation error. |
| `503` | Optimization solver is busy. |

For complete request and response schemas, visit the interactive Swagger documentation at `/docs`.

---

##  API Authentication

EcoDelvy supports optional API-key authentication to protect optimization and result-management endpoints.

To enable authentication, configure the following variable in `.env`:

```env
API_KEY=your-secure-secret-key
```

Restart the backend after changing the configuration.

When authentication is enabled, provide the configured key through the authentication mechanism supported by the API and the web interface.

**Security tip:** Never commit your real `.env` file or expose your API key in a public repository.

---

## ⚙️ Configuration

EcoDelvy uses environment variables for application configuration.

You can configure these through `.env` or the settings module at `src/config/settings.py`.

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | Fleet Route Optimizer API | Application name. |
| `API_HOST` | `127.0.0.1` | API server host. |
| `API_PORT` | `8000` | API server port. |
| `DEBUG` | `false` | Enable or disable debug mode. |
| `API_KEY` | Empty | Optional API authentication key. |
| `DEFAULT_SOLVER` | `ortools` | Default optimization solver (`ortools` / `gurobi`). |
| `ORTOOLS_VEHICLE_PENALTY` | `100000.0` | Vehicle penalty weight for OR-Tools. |
| `GUROBI_VEHICLE_PENALTY` | `1000.0` | Vehicle penalty weight for Gurobi. |
| `DISTANCE_CACHE_DB` | `distance_cache.db` | SQLite distance-cache database path. |
| `OSRM_BASE_URL` | `http://router.project-osrm.org` | OSRM API base URL. |
| `LOG_LEVEL` | `INFO` | Application logging level. |
| `CORS_ORIGINS` | localhost:3000 | Allowed frontend origins. |
| `RESULTS_DIR` | `results` | Directory for saved optimization results. |

---

##  Docker Deployment

Docker provides a convenient way to package and run EcoDelvy in a containerized environment.

### Using Docker Compose

From the project root:

```bash
cd docker
docker-compose up --build
```

If your installation uses the modern Docker Compose plugin, you can alternatively run:

```bash
docker compose up --build
```

### Access the Services

| Service | Local URL |
|---|---|
| Backend API | http://localhost:8000 |
| Web Interface | http://localhost:3000 |

To stop the containers:

```bash
docker-compose down
```

##  Dependencies

### Core Dependencies

- **FastAPI:** High-performance Python API framework.
- **Pydantic:** Data validation and serialization.
- **pydantic-settings:** Environment-based application configuration.
- **OR-Tools:** Constraint programming and route optimization.
- **python-dotenv:** Environment variable management.
- **Uvicorn:** ASGI application server.

### Optional Dependencies

- **Gurobi:** Commercial mathematical optimization solver. Requires an appropriate license and installation.

Exact dependency versions are maintained in the project's requirements files.

---
⭐ If you find this project useful, consider giving it a star and sharing feedback to help improve it.
