# 🏗️ Masar (مسار) - System Architecture & Data Flow

This document details the software architecture, data flow pathways, and performance optimizations implemented in the **Masar Bus Tracking System**.

---

## 🗺️ System Topology

Here is how the mobile clients, backend APIs, caching layer, and AI integrations connect:

```mermaid
graph TD
    %% Clients
    DriverApp[📱 Driver Flutter App]
    UserApp[📱 Passenger Flutter App]

    %% Backend Server
    subgraph Django Server (Daphne ASGI)
        REST[🔌 DRF REST API Views]
        WS[📡 Django Channels WS Consumer]
        Cache[💾 Memory Cache Layer]
    end

    %% Database & Queue
    DB[(🗄️ SQLite / SQL Server)]
    Chan[📣 In-Memory Channel Layer]

    %% Automation & AI
    n8n[🤖 n8n Workflow Engine]
    Gemini[🧠 Gemini AI API]
    Weather[🌤️ OpenWeather API]

    %% Data Flow Connections
    DriverApp -- "1. POST /api/buses/id/update-location/" --> REST
    REST -- "2. Write Logs" --> DB
    REST -- "3. Invalidate Cache" --> Cache
    REST -- "4. Trigger Webhook" --> n8n
    
    REST -- "5. Send Event" --> Chan
    Chan --> WS
    WS -- "6. Broadcast ws://" --> UserApp

    %% AI Workflows
    n8n -- "A. Fetch Weather" --> Weather
    n8n -- "B. Optimize Routings" --> Gemini
    n8n -- "C. Apply Allocation /api/daily-allocations/" --> REST
```

---

## 🔄 Core Data Pathways

### 1. The Tracking Pipeline (Driver to Passenger)
1. **GPS Capture**: The **Driver App** gets location coordinates from the phone's GPS hardware.
2. **HTTP POST**: The Driver App uploads the latitude, longitude, and speed to the Django server.
3. **Processing & Caching**:
   - Django updates the current bus status record in the Database.
   - Django writes a record to the `BusLocationLog` history table.
   - Cache tags relating to active buses and stops are invalidated (`_invalidate_bus_cache()`).
4. **WebSocket Broadcast**: 
   - Django routes the coordinate payload to Daphne Channels.
   - The ASGI channel layer sends the payload to the active `bus-locations` socket group.
   - All connected **User Apps** receive the update via their live TCP socket.

### 2. The AI Optimization Loop
1. **Trigger**: An n8n cron node fires every 30 minutes.
2. **Context Intake**: n8n fetches weather forecasts for Latakia, Syria, and queries the database for current bus distribution metrics.
3. **Gemini Reasoning**: The gathered state is sent to Google's Gemini model to evaluate bus delays or heavy load bottlenecks.
4. **Rescheduling**: Gemini suggests optimal allocations which n8n posts back to the Django API to automatically redirect buses or issue driver instructions.

---

## ⚡ Performance & Optimization Strategies

### 1. In-Memory Channel Layer
* **Dev Setup**: Instead of requiring a separate Redis docker container, the system uses Django's memory-backed channels. This simplifies development deployment (`START_QUICK.bat`).
* **Production Path**: For horizontal scaling, Daphne can be easily pointed to a Redis server by modifying the `CHANNEL_LAYERS` setting in `settings.py`.

### 2. Smart Client Rendering (Ghost Lines & Lerp)
* To maintain a smooth 60fps on mobile screens:
  - **Location Interpolation**: Instead of jumping the bus marker instantly, the Flutter UI uses linear interpolation (lerp) to slide markers smoothly.
  - **Distance Filters**: Path lines (Ghost Lines) discard updates `< 20m` to filter out stationary GPS drift, and discard updates `> 200m` to ignore sudden telemetry glitches.
  - **Thread Separation**: ETA and route mathematical logic are calculated in a background **Isolate** thread to ensure zero UI freezing.
