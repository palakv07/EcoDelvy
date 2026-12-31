# Fleet Route Optimizer - Web UI

React-based web interface for the Fleet Route Optimizer [CVRPTW] - solving Capacitated Vehicle Routing Problem with Time Windows using real-world routing data.

## Features

- 📁 Load JSON problem files with customer data
- 🚀 Solve optimization problems via API (OR-Tools & Gurobi)
- 📊 View comprehensive solution statistics and metrics
- 🗺️ Interactive route visualization on Leaflet map
- 📦 Detailed route information with time windows and loads
- 🚚 Vehicle utilization and saturation metrics
- ⏱️ Real-time log streaming during optimization
- 🌍 Real-world distances using OSRM routing
- 🚦 Traffic-aware time windows (morning/afternoon/evening)

## Setup

1. Install dependencies:
```bash
npm install
```

2. Make sure the backend API is running on `http://localhost:8000`

3. Start the development server:
```bash
npm start
```

The app will open at `http://localhost:3000`

## Usage

1. Open a JSON problem file, drop one onto the panel, or pick an example.
2. Optionally use "Edit selection" to leave out vehicles or customers.
3. Choose "Solve routes". Progress messages stream while it runs.
4. Review the metrics, map, route list and schedule. Reopen past runs under "Saved runs".

Set `REACT_APP_API_URL` if the API is not on `http://localhost:8000` (see `.env.example`).

## Build for Production

```bash
npm run build
```

This creates an optimized production build in the `build/` directory.
