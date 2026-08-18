import hashlib
import json
import random
import threading
import time

import websocket
import udi_interface

LOGGER = udi_interface.LOGGER


class ShellyWebSocketListener:
    """
    Persistent Shelly Gen2+ inbound WebSocket RPC listener.

    Shelly requires at least one request with a valid src before sending
    NotifyStatus / NotifyEvent messages over ws://<host>/rpc.
    """

    def __init__(self, host, callback, username="", password="", reconnect_seconds=5):
        self.host = host
        self.callback = callback
        self.username = username or ""
        self.password = password or ""
        self.reconnect_seconds = reconnect_seconds
        self._stop = threading.Event()
        self._thread = None
        self._request_id = 1000

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run,
            name=f"ShellyWS-{self.host}",
            daemon=True
        )
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _next_id(self):
        self._request_id += 1
        return self._request_id

    @staticmethod
    def _sha256(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _build_auth(self, challenge):
        if not self.password:
            return None

        realm = str(challenge.get("realm") or "")
        nonce = challenge.get("nonce")
        algorithm = str(challenge.get("algorithm") or "SHA-256")

        if not realm or nonce is None:
            return None

        username = self.username or "admin"
        cnonce = random.randint(100000000, 999999999)

        # Firmware 2.x uses an 8-digit hexadecimal nc string.
        # Legacy firmware may return nc in the challenge.
        raw_nc = challenge.get("nc")
        if isinstance(raw_nc, int):
            nc = f"{max(1, raw_nc):08x}"
        elif isinstance(raw_nc, str) and raw_nc:
            try:
                nc = f"{max(1, int(raw_nc, 16)):08x}"
            except Exception:
                nc = "00000001"
        else:
            nc = "00000001"

        ha1 = self._sha256(f"{username}:{realm}:{self.password}")
        ha2 = self._sha256("dummy_method:dummy_uri")
        response = self._sha256(
            f"{ha1}:{nonce}:{nc}:{cnonce}:auth:{ha2}"
        )

        return {
            "realm": realm,
            "username": username,
            "nonce": nonce,
            "cnonce": cnonce,
            "nc": nc,
            "response": response,
            "algorithm": algorithm
        }

    def _send_registration(self, ws, auth=None):
        frame = {
            "id": self._next_id(),
            "src": "eisy_shelly",
            "method": "Shelly.GetStatus"
        }
        if auth:
            frame["auth"] = auth
        ws.send(json.dumps(frame))
        return frame["id"]

    @staticmethod
    def _parse_challenge(message):
        try:
            error = message.get("error") or {}
            if int(error.get("code", 0)) != 401:
                return None

            raw = error.get("message")
            if isinstance(raw, dict):
                return raw
            if isinstance(raw, str):
                return json.loads(raw)
        except Exception:
            return None
        return None

    def _connect_and_listen(self):
        url = f"ws://{self.host}/rpc"
        LOGGER.info("Shelly WebSocket connecting: %s", url)

        ws = websocket.create_connection(
            url,
            timeout=20,
            enable_multithread=True
        )

        try:
            registration_id = self._send_registration(ws)
            authenticated = False
            registered = False

            while not self._stop.is_set():
                raw = ws.recv()
                if raw is None:
                    raise ConnectionError("Shelly WebSocket closed")

                try:
                    message = json.loads(raw)
                except Exception:
                    LOGGER.debug("Non-JSON WebSocket frame from %s", self.host)
                    continue

                # Authentication challenge for the first registration call.
                if message.get("id") == registration_id and message.get("error"):
                    challenge = self._parse_challenge(message)
                    if challenge and not authenticated:
                        auth = self._build_auth(challenge)
                        if not auth:
                            raise PermissionError(
                                "Shelly WebSocket requires authentication; "
                                "configure username/password in PG3x"
                            )
                        registration_id = self._send_registration(ws, auth=auth)
                        authenticated = True
                        continue

                # Registration response means this src is now eligible for notifications.
                if message.get("id") == registration_id and message.get("result") is not None:
                    if not registered:
                        registered = True
                        LOGGER.info(
                            "Shelly WebSocket subscribed for notifications: %s",
                            self.host
                        )
                    # Initial GetStatus result can immediately reconcile IoX.
                    self.callback(self.host, "initial", message.get("result") or {})
                    continue

                method = message.get("method")
                if method in ("NotifyStatus", "NotifyFullStatus"):
                    self.callback(
                        self.host,
                        method,
                        message.get("params") or {}
                    )
                elif method == "NotifyEvent":
                    self.callback(
                        self.host,
                        method,
                        message.get("params") or {}
                    )

        finally:
            try:
                ws.close()
            except Exception:
                pass

    def _run(self):
        while not self._stop.is_set():
            try:
                self._connect_and_listen()
            except Exception as exc:
                if not self._stop.is_set():
                    LOGGER.warning(
                        "Shelly WebSocket %s disconnected: %s; retrying in %ss",
                        self.host,
                        exc,
                        self.reconnect_seconds
                    )
                    self._stop.wait(self.reconnect_seconds)
