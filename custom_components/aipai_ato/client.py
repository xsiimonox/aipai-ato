"""Gerätespezifischer MQTT-WebSocket-Client mit genau einer erlaubten Anfrage."""
import asyncio
from datetime import datetime
import json
import secrets
from zoneinfo import ZoneInfo

import paho.mqtt.client as mqtt

from .protocol import decode


class AtoClient:
    def __init__(self, config, timezone="Europe/Berlin"):
        self.loop = asyncio.get_running_loop()
        self.config = config
        self.timezone = timezone
        self.topic = f"water/{config['serial']}/dev"
        self.ready = asyncio.Event()
        self.pending = None
        self.lock = asyncio.Lock()
        self.started = False
        self.closed = False
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"ato-ha-{secrets.token_hex(6)}", transport="websockets",
        )
        self.client.ws_set_options(path="/mqtt")
        self.client.username_pw_set(config["username"], config["password"])
        self.client.connect_timeout = 5
        self.client.on_connect = self._connect
        self.client.on_subscribe = self._subscribe
        self.client.on_disconnect = self._disconnect
        self.client.on_message = self._message

    def _connect(self, client, userdata, flags, reason, properties):
        if not reason.is_failure:
            client.subscribe(self.topic, qos=0)

    def _subscribe(self, client, userdata, mid, reasons, properties):
        if reasons and all(not reason.is_failure for reason in reasons):
            self.loop.call_soon_threadsafe(self.ready.set)

    def _disconnect(self, client, userdata, flags, reason, properties):
        self.loop.call_soon_threadsafe(self._lost)

    def _lost(self):
        self.ready.clear()
        if self.pending is not None and not self.pending.done():
            self.pending.set_exception(ConnectionError("MQTT-Verbindung getrennt"))

    def _message(self, client, userdata, message):
        if message.topic != self.topic or message.retain or len(message.payload) > 16384:
            return
        try:
            state = decode(json.loads(message.payload))
        except (ValueError, TypeError, UnicodeDecodeError):
            return
        self.loop.call_soon_threadsafe(self._deliver, state)

    def _deliver(self, state):
        if not self.closed and self.pending is not None and not self.pending.done():
            self.pending.set_result(state)

    async def read(self):
        async with self.lock:
            if self.closed:
                raise ConnectionError("Client geschlossen")
            if not self.started:
                self.client.connect_async(self.config["host"], self.config["port"], keepalive=30)
                self.client.loop_start()
                self.started = True
            async with asyncio.timeout(15):
                await self.ready.wait()
                self.pending = self.loop.create_future()
                try:
                    month = datetime.now(ZoneInfo(self.timezone)).month
                    result = self.client.publish(
                        f"water/{self.config['serial']}/mob",
                        json.dumps({"type": "readLog", "month": month}), qos=0, retain=False,
                    )
                    if result.rc != mqtt.MQTT_ERR_SUCCESS:
                        raise ConnectionError("Leseanfrage nicht gesendet")
                    return await self.pending
                finally:
                    self.pending = None

    async def close(self):
        self.closed = True
        self._lost()
        await asyncio.to_thread(self.client.disconnect)
        await asyncio.to_thread(self.client.loop_stop)
