"""Converte DTOs do modelo em estruturas JSON (apresentação)."""
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from enum import Enum


def para_dict(obj):
    if is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: para_dict(getattr(obj, f.name)) for f in fields(obj)}
    if isinstance(obj, Enum):
        return obj.name
    if isinstance(obj, datetime):
        return obj.isoformat(timespec="seconds")
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {(k.name if isinstance(k, Enum) else str(k)): para_dict(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [para_dict(x) for x in obj]
    return obj
