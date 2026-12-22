"""Registro de eventos de seguridad. Nunca recibe contraseñas ni tokens."""
import json
import logging

from flask import request

from .extensions import db
from .models import AuditLog

logger = logging.getLogger("security")


def audit(action, actor_id=None, obj_type=None, obj_id=None, detail=None):
    """Agrega el evento a la sesión (se guarda junto con el cambio, de forma atómica)
    y lo escribe como una línea JSON en los logs."""
    ip = request.remote_addr if request else None
    detail_text = json.dumps(detail, ensure_ascii=False) if detail else None
    db.session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            object_type=obj_type,
            object_id=obj_id,
            detail=detail_text,
            ip=ip,
        )
    )
    logger.info(
        json.dumps(
            {
                "event": action,
                "actor": actor_id,
                "object": [obj_type, obj_id],
                "detail": detail,
                "ip": ip,
            },
            ensure_ascii=False,
        )
    )
