import json
import asyncio
from contextlib import asynccontextmanager
import redis.asyncio as redis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# --- MODERN STARTUP LOGIC ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when FastAPI starts
    app.state.redis = redis.from_url("redis://localhost:6379", decode_responses=True)
    # Start the listener as a background task
    listener_task = asyncio.create_task(redis_listener(app.state.redis))
    yield
    # This runs when FastAPI stops
    listener_task.cancel()
    await app.state.redis.close()

async def redis_listener(r_client):
    """Listens for new orders from Django and broadcasts them to connected stores"""
    pubsub = r_client.pubsub()
    await pubsub.subscribe("order_notifications")
    print("📡 FastAPI is listening for Redis events...")
    try:
        async for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    print(f"New event received: {data.get('event')}")
                    store_id = data.get("restaurant_id")
                    if store_id and store_id in store_connections and store_connections[store_id]:
                        payload = {
                            "type": "NEW_ORDER" if data.get("is_new") else "ORDER_UPDATED",
                            "order": data,
                        }
                        for client in list(store_connections[store_id]):
                            try:
                                await client.send_text(json.dumps(payload))
                            except Exception:
                                store_connections[store_id].discard(client)
                except Exception as e:
                    print(f"Redis Listener Parse Error: {e}")
    except Exception as e:
        print(f"Redis Listener Error: {e}")

app = FastAPI(title="Grocery & Food Real-time Engine", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Tracks active customer tracking connections
customer_connections = {}

# Tracks active store notification WebSocket connections (keyed by restaurant store id)
store_connections: dict[str, set[WebSocket]] = {}

@app.get("/")
async def root():
    return {"status": "Real-time Tracking Server is Online"}

# --- WEBSOCKET FOR TRACKING ---
@app.websocket("/ws/track/driver/{order_id}")
async def driver_tracking(websocket: WebSocket, order_id: str):
    await websocket.accept()
    print(f" Driver {order_id} connected")
    try:
        while True:
            data = await websocket.receive_json()
            # Store in Redis (port 8001 context)
            await app.state.redis.set(f"location_{order_id}", json.dumps(data), ex=3600)
            # Broadcast to customers
            if order_id in customer_connections:
                for client in customer_connections[order_id]:
                    await client.send_json(data)
    except WebSocketDisconnect:
        print(f" Driver {order_id} disconnected")

@app.websocket("/ws/track/customer/{order_id}")
async def customer_tracking(websocket: WebSocket, order_id: str):
    await websocket.accept()
    if order_id not in customer_connections:
        customer_connections[order_id] = []
    customer_connections[order_id].append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        customer_connections[order_id].remove(websocket)

# --- WEBSOCKET FOR STORE NOTIFICATIONS ---
# The admin dashboard connects here (ws://<host>:8001/ws/notifications/{store_id})
# to receive NEW_ORDER / ORDER_UPDATED events published to Redis by Django.
@app.websocket("/ws/notifications/{store_id}")
async def store_notifications(websocket: WebSocket, store_id: str):
    await websocket.accept()
    if store_id not in store_connections:
        store_connections[store_id] = set()
    store_connections[store_id].add(websocket)
    print(f"🔔 Store {store_id} connected to notifications")
    try:
        while True:
            # Keep the socket open; the client stays idle and receives pushed events.
            await websocket.receive_text()
    except WebSocketDisconnect:
        store_connections.get(store_id, set()).discard(websocket)
        print(f"🔔 Store {store_id} disconnected from notifications")