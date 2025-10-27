import os
import json
import logging
from datetime import datetime

audit_logger = logging.getLogger("AUDIT")
audit_logger.setLevel(logging.INFO)

os.makedirs("logs", exist_ok=True)
handler = logging.FileHandler("logs/audit.log")
handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
audit_logger.addHandler(handler)

async def audit_command(command: dict, result: dict, ip: str = "unknown"):
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "ip": ip,
        "command": command,
        "result": result,
        "mode": "sandbox" if command.get("use_sandbox", True) else "real"
    }
    audit_logger.info(json.dumps(record, ensure_ascii=False))
