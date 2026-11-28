"""Eigener lesender Decoder nach AiPai APK 3.1.93; keine Herstellerdateien."""
from __future__ import annotations

from datetime import datetime
import json
import math
import re


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except ValueError:
        return None


def choice(value, allowed):
    value = number(value)
    return int(value) if value in allowed else None


def decode(payload):
    """Fehlende/ungültige Werte bleiben None, Zähler sind keine Volumenwerte."""
    if not isinstance(payload, dict) or payload.get("type") != "readLog":
        raise ValueError("Keine readLog-Antwort")
    temperature = number(payload.get("temp"))
    correction = number(payload.get("tempPlus"))
    if correction == -1000:  # Sentinel der App für nicht vorhandene Korrektur
        correction = None
    duration = number(payload.get("waterTime"))
    result = {
        "temperature_raw": temperature,
        "temperature_correction": correction,
        "temperature": number(temperature + (correction or 0)) if temperature is not None else None,
        "mode": {0: "Traditionell", 1: "Timer"}.get(choice(payload.get("waterMode"), (0, 1))),
        "operation": {0: "Manuell gestoppt", 1: "Freigegeben", 2: "Wassermangel oder Pumpenfehler"}.get(choice(payload.get("isrun"), (0, 1, 2))),
        "duration": duration / 1000 if duration is not None and duration >= 0 else None,
        "device_clock": None,
        "daily_count": None,
        "monthly_count": None,
        "history": {},
    }
    try:
        fields = [choice(payload.get(k), range(lo, hi)) for k, lo, hi in (
            ("year", 2000, 2100), ("month", 1, 13), ("day", 1, 32),
            ("hour", 0, 24), ("minute", 0, 60))]
        clock = datetime(*fields)
        result["device_clock"] = clock.strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        clock = None
    try:
        logs = payload.get("msg")
        logs = json.loads(logs) if isinstance(logs, str) else logs
        if isinstance(logs, dict):
            for key, raw in logs.items():
                if not re.fullmatch(r"m(?:[1-9]|1[0-2])", key) or not isinstance(raw, str):
                    continue
                items = raw.removesuffix(",").split(",")
                if len(items) != 31 or not all(re.fullmatch(r"[0-9]{1,9}", i) for i in items):
                    continue
                result["history"][key] = [int(i) for i in items]
    except (ValueError, TypeError):
        pass
    # Im traditionellen Modus zählt die App keine Nachfüllungen.
    if clock and result["mode"] == "Timer":
        counts = result["history"].get(f"m{clock.month}")
        if counts is not None:
            result["daily_count"] = counts[clock.day - 1]
            result["monthly_count"] = sum(counts)
    return result
