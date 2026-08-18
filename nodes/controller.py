import re
import time
import threading
import unicodedata
import udi_interface

from .rpc import ShellyRPC
from .websocket_listener import ShellyWebSocketListener
from .dynamic_profile import DynamicProfileManager
from .device_primary import ShellyDeviceNode, make_device_address
from .bthome_nodes import (
    BTHomeDeviceNode,
    BTHomeBinaryNode,
    BTHomeTemperatureNode,
    BTHomeHumidityNode,
    BTHomeIlluminanceNode,
    BTHomePressureNode,
    BTHomeAngleNode,
    BTHomePercentNode,
    BTHomeGenericNode,
    make_bthome_address
)
from .device_nodes import (
    ShellySwitchNode,
    ShellyInputNode,
    ShellyLightNode,
    ShellyPM1Node,
    ShellyRGBNode,
    ShellyRGBWNode,
    ShellyCCTNode,
    ShellyCoverNode,
    ShellyEM1Node,
    make_address
)

LOGGER = udi_interface.LOGGER

SHELLY_MODEL_NAMES = {
    "SNDM-0013US": "Shelly Plus Wall Dimmer",
    "S4SW-001P16EU": "Shelly 1PM Gen4",
    "S4SW-002P16EU": "Shelly 2PM Gen4",
    "S4PL-00416EU": "Shelly Power Strip 4 Gen4",
    "SNSW-001P15UL": "Shelly Plus 1PM UL",
    "SNSW-002P15UL": "Shelly Plus 2PM UL",
    "SNSW-001X16EU": "Shelly Plus 1",
    "SNSW-001P16EU": "Shelly Plus 1PM",
    "SNSW-002P16EU": "Shelly Plus 2PM",
    "SNSN-0024X": "Shelly Plus i4",
    "SNSN-0D24X": "Shelly Plus i4 DC",
    "SNPL-00116US": "Shelly Plus Plug US",
    "SNPL-00112EU": "Shelly Plus Plug S",
    "SNDC-0D4P10WW": "Shelly Plus RGBW PM",
    "SPSW-004PE16EU": "Shelly Pro 4PM",
}

Custom = udi_interface.Custom


def safe_node_name(value, fallback="Shelly Device"):
    """Return an IoX/UD Mobile-safe, printable ASCII node name."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^A-Za-z0-9 _().-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .-")
    if not text:
        text = fallback
    return text[:64]


class ShellyController(udi_interface.Node):
    id = "shellycontroller"

    drivers = [
        {"driver": "ST",  "value": 100, "uom": 78},
        {"driver": "GV0", "value": 0, "uom": 56},
    ]

    def __init__(self, polyglot, primary, address, name):
        super().__init__(polyglot, primary, address, name)

        self.poly = polyglot
        self.params = Custom(polyglot, "customparams")
        self.host_components = {}
        self.nodes_by_key = {}
        self.lock = threading.RLock()
        self.rpc = ShellyRPC()
        self.ws_listeners = {}
        self.ws_refresh_lock = threading.RLock()
        self.ws_last_refresh = {}
        self.bthome_nodes = {}
        self.bthome_object_infos = {}
        self.blu_discovered = {}
        self.device_nodes = {}
        self.device_metadata = {}

        # 0.1.13 startup/profile lifecycle.  PG3x sends the START and
        # CONFIGDONE events independently, so discovery is gated until both
        # have occurred and the profile layer has been initialized.
        self.start_seen = False
        self.config_done_seen = False
        self.profile_ready = False
        self.runtime_started = False
        self.profile_init_started = False
        self.dynamic_profiles_requested = True
        self.dynamic_profiles = DynamicProfileManager(self.poly, requested=True)
        self.db_nodes = {}

        self.poly.subscribe(
            self.poly.START,
            self.start,
            address
        )
        self.poly.subscribe(
            self.poly.CUSTOMPARAMS,
            self.parameter_handler
        )
        self.poly.subscribe(
            self.poly.POLL,
            self.poll
        )

        if hasattr(self.poly, "CONFIGDONE"):
            self.poly.subscribe(self.poly.CONFIGDONE, self.config_done)
        else:
            # Old-interface safety path.  0.1.13 requires a current interface,
            # but retaining this guard keeps the static-profile fallback usable.
            self.config_done_seen = True

        # These subscriptions are diagnostic; getJsonProfile/updateJsonProfile
        # use request IDs and their own waitResponse handlers internally.
        if hasattr(self.poly, "PROFILE"):
            self.poly.subscribe(self.poly.PROFILE, self.profile_event)
        if hasattr(self.poly, "UPDATEPROFILEDONE"):
            self.poly.subscribe(self.poly.UPDATEPROFILEDONE, self.profile_update_done)

        # Some udi_interface versions expose a DISCOVER event.
        # Subscribe when available so PG3x's Discover button can invoke it.
        if hasattr(self.poly, "DISCOVER"):
            self.poly.subscribe(
                self.poly.DISCOVER,
                self.discovery_event
            )

        # Universal Devices recommends registering callbacks before ready().
        self.poly.ready()
        self.poly.addNode(self)

    def start(self):
        self.start_seen = True
        self._apply_params()
        if self.config_done_seen:
            self._begin_profile_initialization()
        self._maybe_start_runtime()

    def config_done(self, *args, **kwargs):
        if self.config_done_seen:
            return
        self.config_done_seen = True
        LOGGER.info("PG3x initial configuration received")
        self._apply_params()
        self._begin_profile_initialization()

    def profile_event(self, profile=None, *args, **kwargs):
        LOGGER.debug("PG3x JSON profile response received")

    def profile_update_done(self, *args, **kwargs):
        LOGGER.debug("PG3x JSON profile update completed")

    def _begin_profile_initialization(self):
        with self.lock:
            if self.profile_init_started:
                return
            self.profile_init_started = True
        threading.Thread(
            target=self._initialize_profile_and_restore,
            name="ShellyLocalProfileInit",
            daemon=True,
        ).start()

    def _initialize_profile_and_restore(self):
        try:
            # Do profile/document work only after PG3x configuration is known.
            try:
                self.poly.setCustomParamsDoc()
            except Exception as exc:
                LOGGER.debug("Unable to publish custom-parameter documentation: %s", exc)

            try:
                if hasattr(self.poly, "checkProfile"):
                    self.poly.checkProfile()
                else:
                    self.poly.updateProfile()
            except Exception as exc:
                LOGGER.warning("Static profile check/update failed: %s", exc)

            # A static profile update is asynchronous when one is needed.
            # DynamicProfileManager retries getJsonProfile so it can see the
            # freshly installed 0.1.13 bootstrap profile before discovery.
            self.dynamic_profiles.requested = self.dynamic_profiles_requested
            self.dynamic_profiles.initialize(
                retries=6, retry_delay=1.0, required_editor_id="SL013_MARKER"
            )
            self._capture_db_snapshot()
        except Exception as exc:
            LOGGER.warning("Profile initialization failed; static fallback remains active: %s", exc)
        finally:
            self.profile_ready = True
            self._maybe_start_runtime()

    def _capture_db_snapshot(self):
        try:
            rows = self.poly.getNodesFromDb() or []
            if isinstance(rows, list):
                self.db_nodes = {
                    str(row.get("address")): row
                    for row in rows
                    if isinstance(row, dict) and row.get("address")
                }
                LOGGER.info("Loaded %d saved PG3x node record(s) for restart reconciliation", len(self.db_nodes))
        except Exception as exc:
            LOGGER.debug("PG3x node DB snapshot unavailable: %s", exc)
            self.db_nodes = {}

    def _saved_node_name(self, address, fallback):
        row = self.db_nodes.get(str(address)) or {}
        saved = str(row.get("name") or "").strip()
        return safe_node_name(saved or fallback, fallback)

    def _maybe_start_runtime(self):
        with self.lock:
            if self.runtime_started:
                return
            if not (self.start_seen and self.config_done_seen and self.profile_ready):
                return
            self.runtime_started = True

        self.setDriver("ST", 100, report=True, force=True)
        LOGGER.info(
            "ShellyLocal 0.1.13 runtime starting (dynamic_profiles=%s)",
            "enabled" if self.dynamic_profiles.enabled else "static-fallback",
        )
        self.discover()

    def _apply_params(self):
        p = dict(self.params)
        try:
            timeout = float(p.get("rpc_timeout", 3.5) or 3.5)
        except Exception:
            timeout = 3.5

        dynamic_value = str(p.get("dynamic_profiles", "true") or "true").strip().lower()
        self.dynamic_profiles_requested = dynamic_value not in ("0", "false", "no", "off", "disabled")
        if hasattr(self, "dynamic_profiles"):
            self.dynamic_profiles.requested = self.dynamic_profiles_requested

        self.rpc = ShellyRPC(
            timeout=max(1.0, min(timeout, 15.0)),
            username=str(p.get("username", "") or "").strip(),
            password=str(p.get("password", "") or "")
        )

    def parameter_handler(self, params):
        LOGGER.info("Shelly Local configuration updated")
        try:
            self.params.load(params)
        except Exception as exc:
            LOGGER.warning("Unable to load custom parameters: %s", exc)
        self._apply_params()

        # Credentials or host list may have changed.
        # Recreate WebSocket listeners on the next Discover/start pass.
        for listener in list(self.ws_listeners.values()):
            try:
                listener.stop()
            except Exception:
                pass
        self.ws_listeners = {}

    def _manual_hosts(self):
        raw = str(dict(self.params).get("manual_ips", "") or "")
        hosts = []
        for item in re.split(r"[,;\\s]+", raw):
            item = item.strip()
            if item:
                hosts.append(item)
        return list(dict.fromkeys(hosts))

    def discovery_event(self, *args, **kwargs):
        self.discover()

    def discover(self, command=None):
        hosts = self._manual_hosts()

        if not hosts:
            LOGGER.info(
                "ShellyLocal 0.1.13: no manual_ips configured. "
                "Add one or more Shelly IP addresses in PG3x Configuration."
            )
            self.setDriver("GV0", 0, report=True, force=True)
            return

        LOGGER.info("Testing %d configured Shelly host(s)", len(hosts))

        for host in hosts:
            try:
                self.add_or_refresh_device(host)
            except Exception as exc:
                LOGGER.warning("Unable to add Shelly at %s: %s", host, exc)

        self.setDriver(
            "GV0",
            len(self.host_components),
            report=True,
            force=True
        )

    def _ensure_websocket_listener(self, host):
        if host in self.ws_listeners:
            return

        p = dict(self.params)
        listener = ShellyWebSocketListener(
            host=host,
            callback=self._websocket_notification,
            username=str(p.get("username", "") or "").strip(),
            password=str(p.get("password", "") or "")
        )
        self.ws_listeners[host] = listener
        listener.start()

    def _websocket_notification(self, host, method, params):
        # NotifyStatus payloads are intentionally partial. Querying the device
        # immediately gives IoX one complete, internally consistent snapshot.
        # Coalesce very rapid bursts from the same device.
        now = time.monotonic()
        with self.ws_refresh_lock:
            last = self.ws_last_refresh.get(host, 0.0)
            if now - last < 0.15:
                return
            self.ws_last_refresh[host] = now

        LOGGER.debug("Shelly event %s from %s", method, host)

        if method == "NotifyEvent":
            for event in (params.get("events") or []):
                try:
                    self._handle_bthome_event(host, event)
                except Exception as exc:
                    LOGGER.debug("BLU event handling failed on %s: %s", host, exc)

        try:
            self.refresh_host(host)
        except Exception as exc:
            LOGGER.debug(
                "Immediate refresh after WebSocket event failed for %s: %s",
                host,
                exc
            )

    def _choose_bthome_sensor_class(self, info):
        info = info or {}
        obj_name = str(info.get("obj_name") or "").lower()
        obj_type = str(info.get("type") or "").lower()
        unit = str(info.get("unit") or "").lower()

        if obj_type == "binary_sensor":
            return BTHomeBinaryNode
        if "temperature" in obj_name or "° c" in unit or unit == "c":
            return BTHomeTemperatureNode
        if "humidity" in obj_name:
            return BTHomeHumidityNode
        if "illuminance" in obj_name or "light" == obj_name or "lux" in unit:
            return BTHomeIlluminanceNode
        if "pressure" in obj_name or "hpa" in unit:
            return BTHomePressureNode
        if "rotation" in obj_name or "angle" in obj_name or "degree" in unit or "°" == unit:
            return BTHomeAngleNode
        if "%" in unit:
            return BTHomePercentNode
        return BTHomeGenericNode

    def _load_bthome_dynamic_components(self, host, gateway_id):
        try:
            components = self.rpc.get_components(
                host,
                dynamic_only=True,
                include=["config", "status"]
            )
        except Exception as exc:
            LOGGER.debug("BTHome component scan unsupported on %s: %s", host, exc)
            return

        bthome = [
            c for c in components
            if str(c.get("key", "")).startswith(("bthomedevice:", "bthomesensor:"))
        ]
        if not bthome:
            return

        obj_ids = []
        for comp in bthome:
            key = str(comp.get("key", ""))
            if key.startswith("bthomesensor:"):
                cfg = comp.get("config") or {}
                if cfg.get("obj_id") is not None:
                    obj_ids.append(int(cfg["obj_id"]))

        infos = {}
        if obj_ids:
            try:
                infos = self.rpc.bthome_get_object_infos(host, obj_ids)
            except Exception as exc:
                LOGGER.debug("BTHome.GetObjectInfos failed on %s: %s", host, exc)

        self.bthome_object_infos[host] = infos

        for comp in bthome:
            key = str(comp.get("key"))
            cfg = comp.get("config") or {}
            status = comp.get("status") or {}
            node_key = (host, key)
            node = self.bthome_nodes.get(node_key)

            if key.startswith("bthomedevice:"):
                display = str(cfg.get("name") or "").strip()
                if not display:
                    display = f"BLU {cfg.get('addr') or key}"
                cls = BTHomeDeviceNode
                info = None
            else:
                obj_id = cfg.get("obj_id")
                info = infos.get(int(obj_id)) if obj_id is not None else {}
                obj_name = str((info or {}).get("obj_name") or "Sensor")
                display = str(cfg.get("name") or "").strip()
                if not display:
                    display = f"BLU {obj_name}"
                    if cfg.get("idx") not in (None, 0):
                        display += f" {cfg.get('idx')}"
                cls = self._choose_bthome_sensor_class(info)

            display = safe_node_name(display, "Shelly BLU Device")

            if node is None:
                address = make_bthome_address(gateway_id, key)
                display = self._saved_node_name(address, display)
                gateway_node = self.device_nodes.get(host)
                primary = gateway_node.address if gateway_node else "controller"
                if key.startswith("bthomedevice:"):
                    node = cls(
                        self.poly, primary, address, display,
                        self, host, key, cfg
                    )
                else:
                    node = cls(
                        self.poly, primary, address, display,
                        self, host, key, cfg, info
                    )
                self.poly.addNode(node)
                self.bthome_nodes[node_key] = node
                LOGGER.info("Added %s from gateway %s (%s)", display, host, key)

            node.update_from_status(status)

    def _provision_bthome_sensors(self, host, device_key):
        try:
            device_id = int(str(device_key).split(":", 1)[1])
            cfg = self.rpc.call(
                host, "BTHomeDevice.GetConfig", {"id": device_id}
            )
            addr = cfg.get("addr")
            if not addr:
                return

            known = self.rpc.bthome_get_known_objects(host, device_id)
            objects = known.get("objects") or []

            for obj in objects:
                if obj.get("component"):
                    continue
                try:
                    self.rpc.bthome_add_sensor(
                        host,
                        addr,
                        int(obj["obj_id"]),
                        int(obj.get("idx", 0))
                    )
                    LOGGER.info(
                        "Added BLU sensor object %s:%s on %s",
                        obj.get("obj_id"), obj.get("idx", 0), host
                    )
                except Exception as exc:
                    LOGGER.debug("Unable to add BLU sensor object on %s: %s", host, exc)

            self._load_bthome_dynamic_components(host, host)

        except Exception as exc:
            LOGGER.debug("BLU sensor provisioning failed on %s: %s", host, exc)

    def _handle_bthome_event(self, host, event):
        component = str(event.get("component") or "")
        event_name = str(event.get("event") or "")

        if component == "bthome" and event_name == "device_discovered":
            device = event.get("device") or {}
            addr = device.get("addr")
            if not addr:
                return

            self.blu_discovered[(host, addr)] = device
            LOGGER.info(
                "BLU discovered on %s: %s %s RSSI=%s encrypted=%s",
                host, device.get("local_name") or "BTHome",
                addr, device.get("rssi"), device.get("encrypted")
            )

            # For an unencrypted BTHome device, automatically register it
            # with the gateway if not already registered.
            if not device.get("encrypted"):
                try:
                    result = self.rpc.bthome_add_device(
                        host,
                        addr,
                        name=device.get("local_name")
                    )
                    added = result.get("added") or result.get("key")
                    if added:
                        LOGGER.info("Registered BLU device %s as %s", addr, added)
                        timer = threading.Timer(
                            2.0,
                            self._provision_bthome_sensors,
                            args=(host, added)
                        )
                        timer.daemon = True
                        timer.start()
                except Exception as exc:
                    # "already exists" is harmless; refresh below will pick it up.
                    LOGGER.debug("BLU device registration on %s: %s", host, exc)

        elif component.startswith("bthomedevice:"):
            # Button/remote events are logged immediately; status refresh follows.
            if event_name in (
                "single_push", "double_push", "triple_push",
                "long_push", "long_double_push", "long_triple_push",
                "rotate_left", "rotate_right", "new_objects"
            ):
                LOGGER.info("BLU event from %s via %s: %s", component, host, event_name)

            if event_name == "new_objects":
                timer = threading.Timer(
                    1.0,
                    self._provision_bthome_sensors,
                    args=(host, component)
                )
                timer.daemon = True
                timer.start()

    def cmd_blu_discover(self, command=None):
        hosts = self._manual_hosts()
        if not hosts:
            LOGGER.warning("Discover BLU requires at least one Shelly gateway IP in manual_ips")
            return

        started = 0
        for host in hosts:
            try:
                self.rpc.bthome_start_discovery(host, 30)
                LOGGER.info("Started 30-second BLU discovery on %s", host)
                started += 1
            except Exception as exc:
                LOGGER.warning(
                    "BLU discovery unavailable on %s: %s. "
                    "Confirm Bluetooth/BTHome support and Bluetooth is enabled.",
                    host, exc
                )

        LOGGER.info("BLU discovery started on %d gateway(s)", started)

    def _device_capability_label(self, host):
        try:
            comps = self.rpc.get_components(
                host,
                dynamic_only=False,
                include=["config"]
            )
        except Exception:
            return ""

        counts = {}
        for comp in comps:
            key = str(comp.get("key") or "")
            if ":" not in key:
                continue
            ctype = key.split(":", 1)[0]
            counts[ctype] = counts.get(ctype, 0) + 1

        parts = []
        if counts.get("switch"):
            n = counts["switch"]
            parts.append(f"{n}-channel relay" if n > 1 else "relay")
        if counts.get("light"):
            n = counts["light"]
            parts.append(f"{n}-channel dimmer" if n > 1 else "dimmer")
        if counts.get("input"):
            n = counts["input"]
            parts.append(f"{n} inputs")
        if counts.get("rgbw"):
            parts.append("RGBW")
        elif counts.get("rgb"):
            parts.append("RGB")
        elif counts.get("cct"):
            parts.append("tunable white")
        if counts.get("cover"):
            parts.append("cover")
        if counts.get("pm1") or counts.get("em1") or counts.get("switch"):
            # switch status commonly carries embedded PM values; wording stays generic.
            if any(counts.get(x) for x in ("pm1", "em1")):
                parts.append("metering")

        return ", ".join(parts)

    def _device_display_name(self, info, sys_config=None, host=None):
        sys_config = sys_config or {}
        configured = ""
        device_cfg = sys_config.get("device") if isinstance(sys_config, dict) else None
        if isinstance(device_cfg, dict):
            configured = str(device_cfg.get("name") or "").strip()

        model = str(info.get("model") or "").strip()
        app = str(info.get("app") or "").strip()
        friendly = SHELLY_MODEL_NAMES.get(model)

        if not friendly:
            # Prefer a human-readable app name if firmware supplies one.
            if app and app.lower() not in ("switch", "light", "device"):
                friendly = app
            else:
                cap = self._device_capability_label(host) if host else ""
                friendly = f"Shelly {cap}".strip() if cap else "Shelly Device"

        # Keep the user's own Shelly name but always say what the hardware is.
        if configured:
            if configured.lower() in friendly.lower():
                return safe_node_name(configured)
            return safe_node_name(f"{configured} - {friendly}")

        device_id = str(info.get("id") or "")
        suffix = device_id.rsplit("-", 1)[-1][-6:] if device_id else ""
        return safe_node_name(f"{friendly} {suffix}".strip())

    def _ensure_device_primary(self, host, info):
        existing = self.device_nodes.get(host)
        if existing:
            return existing

        device_id = str(info.get("id") or info.get("mac") or host).lower()
        addr = make_device_address(device_id)

        try:
            sys_cfg = self.rpc.call(host, "Sys.GetConfig")
        except Exception:
            sys_cfg = {}

        name = self._device_display_name(info, sys_cfg, host)
        name = self._saved_node_name(addr, name)

        # IoX primary-node rule: a primary node references its own address.
        # Functional child nodes reference this physical device's address.
        node = ShellyDeviceNode(
            self.poly,
            addr,
            addr,
            name,
            self,
            host,
            info
        )
        self.poly.addNode(node)
        self.device_nodes[host] = node

        self.device_metadata[host] = {
            "id": info.get("id"),
            "mac": info.get("mac"),
            "model": info.get("model"),
            "generation": info.get("gen"),
            "firmware": info.get("ver"),
            "firmware_build": info.get("fw_id"),
            "application": info.get("app"),
            "profile": info.get("profile"),
            "authentication_enabled": info.get("auth_en"),
        }

        LOGGER.info(
            "Shelly device %s: id=%s mac=%s model=%s gen=%s fw=%s fw_id=%s app=%s profile=%s auth=%s",
            name,
            info.get("id"),
            info.get("mac"),
            info.get("model"),
            info.get("gen"),
            info.get("ver"),
            info.get("fw_id"),
            info.get("app"),
            info.get("profile"),
            info.get("auth_en"),
        )

        self.refresh_device_info(host)
        return node

    def refresh_device_info(self, host):
        node = self.device_nodes.get(host)
        if not node:
            return

        try:
            info = self.rpc.get_info(host)
            wifi = {}
            sys_status = {}

            try:
                wifi = self.rpc.wifi_get_status(host)
            except Exception as exc:
                LOGGER.debug("Wifi.GetStatus unavailable for %s: %s", host, exc)

            try:
                sys_status = self.rpc.sys_get_status(host)
            except Exception as exc:
                LOGGER.debug("Sys.GetStatus unavailable for %s: %s", host, exc)

            node.update_device_info(info, wifi, sys_status)

            meta = self.device_metadata.setdefault(host, {})
            meta.update({
                "id": info.get("id"),
                "mac": info.get("mac"),
                "model": info.get("model"),
                "generation": info.get("gen"),
                "firmware": info.get("ver"),
                "firmware_build": info.get("fw_id"),
                "application": info.get("app"),
                "profile": info.get("profile"),
                "authentication_enabled": info.get("auth_en"),
                "wifi_status": wifi.get("status") if isinstance(wifi, dict) else None,
                "ssid": wifi.get("ssid") if isinstance(wifi, dict) else None,
                "ip": wifi.get("sta_ip") if isinstance(wifi, dict) else None,
                "rssi": wifi.get("rssi") if isinstance(wifi, dict) else None,
                "uptime": sys_status.get("uptime") if isinstance(sys_status, dict) else None,
                "ram_free": sys_status.get("ram_free") if isinstance(sys_status, dict) else None,
            })
        except Exception as exc:
            LOGGER.warning("Device-info refresh failed for %s: %s", host, exc)
            try:
                node.setDriver("ST", 0, report=True)
            except Exception:
                pass

    def add_or_refresh_device(self, host):
        info = self.rpc.get_info(host)
        device_id = str(info.get("id") or info.get("mac") or host).lower()
        model = str(info.get("model") or info.get("app") or "Shelly")
        device_node = self._ensure_device_primary(host, info)
        device_primary = device_node.address

        try:
            components = self.rpc.get_components(
                host,
                dynamic_only=False,
                include=["config", "status"]
            )
        except Exception:
            cfg = self.rpc.get_config(host)
            sts = self.rpc.get_status(host)
            components = []
            for key, status in sts.items():
                if ":" in key and isinstance(status, dict):
                    components.append({
                        "key": key,
                        "config": cfg.get(key, {}) if isinstance(cfg, dict) else {},
                        "status": status
                    })

        self.host_components.setdefault(host, {})

        supported = {
            "switch": ShellySwitchNode,
            "input": ShellyInputNode,
            "light": ShellyLightNode,
            "pm1": ShellyPM1Node,
            "rgb": ShellyRGBNode,
            "rgbw": ShellyRGBWNode,
            "cct": ShellyCCTNode,
            "cover": ShellyCoverNode,
            "em1": ShellyEM1Node,
        }

        for comp in components:
            component_key = str(comp.get("key") or "")
            if ":" not in component_key:
                continue
            component_type, component_id = component_key.split(":", 1)
            if component_type not in supported:
                continue

            component_cfg = comp.get("config") or {}
            component_status = comp.get("status") or {}
            key = (host, component_key)
            node = self.nodes_by_key.get(key)

            if node is None:
                address = make_address(device_id, component_key)
                configured_name = str(component_cfg.get("name") or "").strip()
                if configured_name:
                    label = configured_name
                else:
                    type_label = {
                        "switch": "Output",
                        "input": "Input",
                        "light": "Dimmer",
                        "pm1": "Power Meter",
                        "rgb": "RGB",
                        "rgbw": "RGBW",
                        "cct": "Tunable White",
                        "cover": "Cover",
                        "em1": "Energy Meter",
                    }[component_type]
                    try:
                        human_channel = int(component_id) + 1
                    except Exception:
                        human_channel = component_id
                    device_label = self._device_display_name(info, {}, host)
                    # Avoid repeating a user custom name if present; child labels are concise.
                    label = f"{type_label} {human_channel} - {device_label}"

                label = safe_node_name(label, f"Shelly {component_type}")
                label = self._saved_node_name(address, label)

                base_cls = supported[component_type]
                cls = self.dynamic_profiles.class_for_component(
                    base_cls, component_type, component_status
                )
                node = cls(self.poly, device_primary, address, label, self, host, component_id)
                self.poly.addNode(node)
                self.nodes_by_key[key] = node
                self.host_components[host][component_key] = address
                LOGGER.info("Added %s at %s from component %s", label, host, component_key)

            node.update_from_status(component_status)

        self._load_bthome_dynamic_components(host, device_id)
        self._ensure_websocket_listener(host)

    def refresh_host(self, host):
        self.refresh_device_info(host)
        try:
            components = self.rpc.get_components(
                host,
                dynamic_only=False,
                include=["status"]
            )
            for comp in components:
                component_key = str(comp.get("key") or "")
                status = comp.get("status") or {}
                node = self.nodes_by_key.get((host, component_key))
                if node and isinstance(status, dict):
                    node.update_from_status(status)
        except Exception:
            status = self.rpc.get_status(host)
            for component_key, component_status in status.items():
                node = self.nodes_by_key.get((host, component_key))
                if node and isinstance(component_status, dict):
                    node.update_from_status(component_status)

        try:
            info = self.rpc.get_info(host)
            gateway_id = str(info.get("id") or info.get("mac") or host).lower()
            self._load_bthome_dynamic_components(host, gateway_id)
        except Exception as exc:
            LOGGER.debug("Dynamic BLU refresh failed for %s: %s", host, exc)

    def refresh_all(self):
        with self.lock:
            for host in list(self.host_components.keys()):
                try:
                    self.refresh_host(host)
                except Exception as exc:
                    LOGGER.debug(
                        "Refresh failed for %s: %s",
                        host,
                        exc
                    )

    def poll(self, polltype):
        if polltype == "shortPoll":
            self.refresh_all()

    def cmd_discover(self, command=None):
        self.discover()

    def cmd_query(self, command=None):
        self.refresh_all()
        self.reportDrivers()

    commands = {
        "DISCOVER": cmd_discover,
        "BLUDISC": cmd_blu_discover,
        "QUERY": cmd_query
    }
