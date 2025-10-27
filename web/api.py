from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from typing import Optional
from handlers.command_handler import handle_command
from config.settings import settings
from utils.audit import audit_command
from notifications.telegram import send_telegram_message

# ПЕРЕМЕЩЕНО: создание app должно быть в начале файла
app = FastAPI(title="Tinkoff Executor Bot")

# Защита от Host Header Injection
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0", "your.vps.ip"]
)

class TradeCommand(BaseModel):
    action: str
    figi: Optional[str] = None
    direction: Optional[str] = None
    quantity: Optional[int] = None
    order_type: Optional[str] = None
    price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

def verify_token(authorization: str = Header(...)):
    if authorization != f"Bearer {settings.EXECUTOR_SECRET}":
        raise HTTPException(status_code=403, detail="Invalid token")
    return True

@app.on_event("startup")
async def startup():
    from core.api_client import initialize_client
    from core.position_monitor import start_order_monitoring
    from monitoring.metrics import start_metrics_server
    await initialize_client()
    await start_order_monitoring()
    start_metrics_server()

@app.on_event("shutdown")
async def shutdown_event():
    from core.position_monitor import stop_order_monitoring
    mode_tag = "[SANDBOX] " if settings.USE_SANDBOX else "[REAL] "
    await send_telegram_message(f"{mode_tag}🔴 Робот остановлен")
    await stop_order_monitoring()

@app.get("/health")
async def health_check():
    return {"status": "ok", "mode": "sandbox" if settings.USE_SANDBOX else "real"}

@app.post("/command")
async def receive_command(command: TradeCommand, request: Request, _: bool = Depends(verify_token)):
    ip = request.client.host if request.client else "unknown"
    cmd_dict = command.dict()
    try:
        result = await handle_command(cmd_dict)
        await audit_command(cmd_dict, result, ip)
        return {"status": "ok", "details": result}
    except Exception as e:
        await audit_command(cmd_dict, {"error": str(e)}, ip)
        raise HTTPException(status_code=500, detail=str(e))