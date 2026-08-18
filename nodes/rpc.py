import itertools
import requests
from requests.auth import HTTPDigestAuth


class ShellyRPC:
    """Minimal local Shelly Gen2+ JSON-RPC client."""

    def __init__(self, timeout=3.5, username="", password=""):
        self.timeout = timeout
        self.username = username or ""
        self.password = password or ""
        self._ids = itertools.count(1)

    def _auth(self):
        if self.username or self.password:
            return HTTPDigestAuth(self.username or "admin", self.password)
        return None

    def call(self, host, method, params=None):
        url = f"http://{host}/rpc"
        payload = {
            "id": next(self._ids),
            "src": "eisy_shelly",
            "method": method,
            "params": params or {}
        }

        response = requests.post(
            url,
            json=payload,
            timeout=self.timeout,
            auth=self._auth(),
            headers={"Connection": "close"}
        )
        response.raise_for_status()

        data = response.json()
        if "error" in data:
            raise RuntimeError(f"{method}: {data['error']}")

        return data.get("result", data)

    def get_info(self, host):
        return self.call(host, "Shelly.GetDeviceInfo")

    def get_status(self, host):
        return self.call(host, "Shelly.GetStatus")

    def get_config(self, host):
        return self.call(host, "Shelly.GetConfig")


    def get_components(self, host, dynamic_only=False, include=None):
        """Return all pages from Shelly.GetComponents."""
        include = include or ["config", "status"]
        offset = 0
        components = []

        while True:
            result = self.call(
                host,
                "Shelly.GetComponents",
                {
                    "offset": offset,
                    "include": include,
                    "dynamic_only": bool(dynamic_only)
                }
            )
            page = result.get("components") or []
            components.extend(page)

            total = int(result.get("total", len(components)) or 0)
            if not page or len(components) >= total:
                break

            offset = int(result.get("offset", offset)) + len(page)

        return components

    def bthome_get_object_infos(self, host, obj_ids):
        ids = sorted({int(x) for x in obj_ids})
        if not ids:
            return {}

        offset = 0
        found = {}

        while True:
            result = self.call(
                host,
                "BTHome.GetObjectInfos",
                {"obj_ids": ids, "offset": offset}
            )
            objects = result.get("objects") or []
            for obj in objects:
                if obj.get("obj_id") is not None:
                    found[int(obj["obj_id"])] = obj

            total = int(result.get("total", len(found)) or 0)
            if not objects or len(found) >= total:
                break

            offset = int(result.get("offset", offset)) + len(objects)

        return found

    def bthome_start_discovery(self, host, duration=30):
        return self.call(
            host,
            "BTHome.StartDeviceDiscovery",
            {"duration": int(duration)}
        )

    def bthome_add_device(self, host, addr, name=None, key=None):
        config = {"addr": addr}
        if name:
            config["name"] = name
        if key:
            config["key"] = key
        return self.call(host, "BTHome.AddDevice", {"config": config})

    def bthome_get_known_objects(self, host, device_id):
        return self.call(
            host,
            "BTHomeDevice.GetKnownObjects",
            {"id": int(device_id)}
        )

    def bthome_add_sensor(self, host, addr, obj_id, obj_idx=0, name=None):
        config = {
            "addr": addr,
            "obj_id": int(obj_id),
            "obj_idx": int(obj_idx)
        }
        if name:
            config["name"] = name
        return self.call(host, "BTHome.AddSensor", {"config": config})


    def wifi_get_status(self, host):
        return self.call(host, "WiFi.GetStatus")

    def sys_get_status(self, host):
        return self.call(host, "Sys.GetStatus")
