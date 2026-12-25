"""WebSocket endpoint for real-time job and notification updates."""
import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.security import decode_token
from app.core.ws_manager import ws_manager
from app.db.session import SessionLocal
from app.repositories.repos import UserRepository

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        user = UserRepository(db).get_by_id(user_id)
        if not user or not user.is_active:
            await websocket.close(code=4401)
            return
    finally:
        db.close()

    await ws_manager.connect(user_id, websocket)
    try:
        await websocket.send_json({"type": "connected", "message": "Real-time updates active."})
        while True:
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
