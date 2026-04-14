# Context-Aware Hybrid Management (n8n)

This workflow implements:
- Django API stop and route context extraction (no MSSQL node required)
- OSM (Overpass API) place identity enrichment in 200m radius
- Cyclical time encoding (sin/cos)
- Live weather context injection
- LLM demand prediction and autonomous fleet decisions
- Driver notification and emergency dispatch integration

## Workflow File
- n8n-context-aware-hybrid-workflow.json

## What This Workflow Does
1. Pulls route and stop coordinates from Django API.
2. Pulls live weather from OpenWeatherMap.
3. Builds Overpass queries per stop (200m radius).
4. Extracts nearby POI identity (university, hospital, market, transit).
5. Aggregates stop-level context into route-level context.
6. Sends context to LLM (Gemini) for demand prediction and fleet decision.
7. Pushes recommendations to Django webhook.
8. Notifies drivers if extra buses are needed.
9. Triggers emergency dispatch for overloaded routes.

## Required Credentials / Keys
1. OpenWeatherMap API key:
   - Replace YOUR_OPENWEATHER_API_KEY in Fetch Live Weather node
2. Gemini API key:
   - Replace YOUR_GEMINI_API_KEY in Call LLM Planner node

## Backend Endpoints Used
- GET /api/bus-lines/
- GET /api/buses/active/
- POST /api/webhooks/n8n-predictions/
- POST /api/driver-notifications/send/
- POST /api/emergency-dispatch/

Default URLs in workflow use localhost:
- http://localhost:8000/...

If backend is exposed through ngrok, replace localhost with your ngrok URL.

## Import Steps
1. Open n8n UI.
2. Create a new workflow.
3. Import from file: n8n-context-aware-hybrid-workflow.json
4. Confirm backend URL values (localhost or your ngrok URL).
5. Add API keys in weather and LLM nodes.
6. Execute once manually to validate data flow.
7. Activate workflow.

## Notes
- Schedule is every 20 minutes by default.
- You can lower to every 10 minutes for tighter control.
- Overpass API may rate limit if stop count is very large.
   Consider reducing active stops or adding per-route filtering in API payload.
- Fetch OSM Nearby POI is configured to be timeout-tolerant (never hard-fail), with lighter query radius and rotating Overpass endpoints.
- Emergency dispatch is triggered when predicted_waiting >= 100 or extra buses >= 2.

## Optional Hardening
1. Add retry logic for OSM and LLM nodes.
2. Add dead-letter logging node for failed runs.
3. Store recommendations in a database table for audit and model calibration.
4. Add weather fallback (cached last known weather) when API fails.
