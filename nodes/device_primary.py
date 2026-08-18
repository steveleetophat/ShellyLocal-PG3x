import hashlib
import udi_interface


def make_device_address(device_id):
    raw = str(device_id).lower().encode("utf-8")
    return ("sd" + hashlib.sha1(raw).hexdigest()[:12])[:14]


class ShellyDeviceNode(udi_interface.Node):
    id = "shellydevice"

    drivers = [
        {"driver":"ST",  "value":0, "uom":78},  # Online
        {"driver":"GV0", "value":0, "uom":12},  # Wi-Fi RSSI dBm
        {"driver":"GV1", "value":0, "uom":56},  # Generation
        {"driver":"GV2", "value":0, "uom":20},  # Uptime hours
        {"driver":"GV3", "value":0, "uom":56},  # Free RAM KB
        {"driver":"GV4", "value":0, "uom":78},  # Authentication enabled
    ]

    def __init__(self, polyglot, primary, address, name, controller, host, device_info=None):
        super().__init__(polyglot, primary, address, name)
        self.controller = controller
        self.host = host
        self.device_info = device_info or {}

    def cmd_query(self, command=None):
        self.controller.refresh_device_info(self.host)

    def update_device_info(self, info, wifi=None, sys=None):
        self.device_info = info or self.device_info
        wifi = wifi or {}
        sys = sys or {}

        self.setDriver("ST", 100, report=True)

        if wifi.get("rssi") is not None:
            self.setDriver("GV0", float(wifi["rssi"]), report=True)

        if self.device_info.get("gen") is not None:
            self.setDriver("GV1", int(self.device_info["gen"]), report=True)

        if sys.get("uptime") is not None:
            hours = round(float(sys["uptime"]) / 3600.0, 2)
            self.setDriver("GV2", hours, report=True)

        if sys.get("ram_free") is not None:
            self.setDriver("GV3", round(float(sys["ram_free"]) / 1024.0), report=True)

        if self.device_info.get("auth_en") is not None:
            self.setDriver(
                "GV4",
                100 if self.device_info.get("auth_en") else 0,
                report=True
            )

    commands = {"QUERY": cmd_query}
