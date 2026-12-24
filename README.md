# Lucky9 Fleet Platform

Professional demo of the Lucky9 inventory, detailer CRM, car status, rented cars, and margin platform.

The stack is a Python + Flask API, MongoDB 7, a React dark-mode administrator dashboard, a Python MCP server, and a native SwiftUI Detailer CRM app that opens in Xcode.

## Quick start

```bash
cp .env.example .env
# edit .env and set DEEPSEEK_API_KEY
docker compose up --build
```

Then open:

- Dashboard: [http://localhost:3000](http://localhost:3000)
- API health: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
- MCP Streamable HTTP: [http://localhost:8001/mcp](http://localhost:8001/mcp)

The live AI agent needs `DEEPSEEK_API_KEY`. If the key is missing, the rest of the demo still runs and the agent panel shows a configuration message. There are no canned AI replies.

## Local development (without rebuilding images)

1. Start MongoDB (`docker compose up mongo`).
2. Backend:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export MONGO_URI=mongodb://localhost:27017/lucky9
export PHOTO_UPLOAD_DIR=./uploads
export MCP_SERVER_URL=http://localhost:8001/mcp
python wsgi.py
```

For local Flask without Gunicorn, run `flask --app wsgi:app run --port 8000` after setting `FLASK_APP=wsgi:app`. Prefer Gunicorn for SSE:

```bash
gunicorn -c gunicorn.conf.py wsgi:app
```

3. MCP server:

```bash
cd mcp
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export BACKEND_URL=http://localhost:8000/api/v1
python server.py
```

Stdio transport for Cursor or another MCP client:

```bash
MCP_TRANSPORT=stdio BACKEND_URL=http://localhost:8000/api/v1 python server.py --stdio
```

4. Frontend:

```bash
cd frontend
npm install
npm run dev
```

Vite serves the dashboard at [http://localhost:5173](http://localhost:5173) and proxies `/api` to Flask.

## iOS Detailer CRM (Xcode)

1. Start the backend so `http://localhost:8000/api/v1/health` is healthy.
2. Open `ios/Lucky9Detailer/Lucky9Detailer.xcodeproj` in Xcode.
3. Choose an iPhone Simulator and press Run. Simulator builds do not need a signing team.
4. Pick Mei Ling Chan (`DET-01`, Cleaner) for the hero work order `WO-010` / `L9-010`.

On a physical iPhone, open Settings in the app and set the Server URL to `http://<Mac-LAN-IP>:8000/api/v1`. The Mac and iPhone must be on the same network, and port 8000 must be reachable.

The iOS app uses the same Flask API as the web dashboard. Task ticks, photo uploads, and **Complete Work Order / Mark Ready** sync live to Inventory, Car Status, and Lucky9 Agent.

## Cursor MCP

With the stack running, add an MCP server that launches:

```bash
MCP_TRANSPORT=stdio BACKEND_URL=http://localhost:8000/api/v1 python /Users/nikhilbezwada/lucky9/mcp/server.py --stdio
```

Or connect over Streamable HTTP at `http://localhost:8001/mcp`.

## Presenter walkthrough (about 10–12 minutes)

1. Open **Inventory**. Point at 12 own cars · 5 currently earning · 4 idle · 3 with detailers, then the **Rented cars** section. Lucky9 Agent is open beside the dashboard. Use a suggested message such as “Summarize the fleet” or “Which rented cars haven't covered their cost?”, and watch the live steps and the records that open in the agent panel.
2. Open `RENT-001` and show rent, fuel, tolls, driver revenue after Uber's cut, Lucky9 share and margin.
3. Filter Make = Toyota, then Status = With detailer. Ask the agent to group by status, sort by next service due, and flag cars that need attention. Open `L9-010` and read the AI car description.
4. Open **Car Status**. Show the three columns, including rented cars tagged Rented under currently being used, and the dark Hong Kong map with rented-car markers. Open `L9-001` for live speed/location, then `L9-010` (detailing, no live speed).
5. Place the Xcode Simulator beside the browser. In **Servicing**, tick flow starts on the iOS app. Optionally click **Random photo check** after a task is pending. Rented cars cannot be sent to servicing.
6. In the iOS app, pick Mei Ling Chan and tick a `WO-010` task so it becomes Pending. On the Servicing tab, request a photo, have the detailer tap **Attach sample photo**, then Sign off. After the last task is signed off, `L9-010` flips to Idle.
7. Return to Inventory, confirm counts, and ask the agent “Which cars are idle?”
8. In Lucky9 Agent: “Send L9-006 to Mei Ling Chan.” Then tick a task in the iOS app and ask the agent to request photo evidence for that pending task.
9. Ask the agent to start a rental, log driver revenue, fuel and tolls, then ask for that rental's margin. Try “Send RENT-001 to Mei Ling Chan” and confirm it refuses.
10. Open **Margin & Profitability** for November 2026. Show own fleet, rented cars and combined margin, `L9-004`, in-use revenue vs costs, idle maintenance, and servicing. Switch to December MTD and ask “Which cars are unprofitable?”
11. Close by mentioning consultation (meet as needed for bug fixes, updates, and requirement changes). Reset fleet data from **Settings** if needed.

## Demo notes

- Speed/location telemetry and photo images are sample data. AI answers come from a live DeepSeek agent with MCP tools.
- Company revenue uses an illustrative 30% share of driver revenue after Uber's cut, for own cars and rented cars.
- Rented-car margin = Lucky9 share − rent − fuel − tolls − other costs. A rental counts in the month it starts.
- Completing a work order is gated behind **Complete Work Order / Mark Ready** after tasks and requested photos are done. The car then becomes idle.
- Consultation is a service talking point, not a product feature.

## Tests

```bash
cd backend
pytest
```

Integration tests skip automatically if MongoDB is not reachable.
