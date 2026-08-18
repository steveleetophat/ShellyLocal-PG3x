import hashlib
import udi_interface


def make_bthome_address(gateway_id, component_key):
    raw = f"{gateway_id}:{component_key}".lower().encode("utf-8")
    return ("bt" + hashlib.sha1(raw).hexdigest()[:12])[:14]


class _BaseBTHomeSensor(udi_interface.Node):
    def __init__(self, polyglot, primary, address, name, controller,
                 host, component_key, config=None, info=None):
        super().__init__(polyglot, primary, address, name)
        self.controller = controller
        self.host = host
        self.component_key = component_key
        self.config = config or {}
        self.info = info or {}

    def cmd_query(self, command=None):
        self.controller.refresh_host(self.host)

    commands = {"QUERY": cmd_query}


class BTHomeDeviceNode(udi_interface.Node):
    id = "bthomedevice"
    drivers = [
        {"driver": "ST", "value": 0, "uom": 51},   # battery %
        {"driver": "GV0", "value": 0, "uom": 12},  # RSSI dB/dBm-like display
        {"driver": "GV1", "value": 0, "uom": 78},  # paired
    ]

    def __init__(self, polyglot, primary, address, name, controller,
                 host, component_key, config=None):
        super().__init__(polyglot, primary, address, name)
        self.controller = controller
        self.host = host
        self.component_key = component_key
        self.config = config or {}

    def update_from_status(self, s):
        if s.get("battery") is not None:
            self.setDriver("ST", float(s["battery"]), report=True)
        if s.get("rssi") is not None:
            self.setDriver("GV0", float(s["rssi"]), report=True)
        if s.get("paired") is not None:
            self.setDriver("GV1", 100 if s["paired"] else 0, report=True)

    def cmd_query(self, command=None):
        self.controller.refresh_host(self.host)

    commands = {"QUERY": cmd_query}


class BTHomeBinaryNode(_BaseBTHomeSensor):
    id = "bthomebinary"
    drivers = [{"driver": "ST", "value": 0, "uom": 78}]

    def update_from_status(self, s):
        v = s.get("value")
        if v is not None:
            self.setDriver("ST", 100 if bool(v) else 0, report=True)


class BTHomeTemperatureNode(_BaseBTHomeSensor):
    id = "bthometemp"
    drivers = [{"driver": "ST", "value": 0, "uom": 4}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomeHumidityNode(_BaseBTHomeSensor):
    id = "bthomehumidity"
    drivers = [{"driver": "ST", "value": 0, "uom": 22}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomeIlluminanceNode(_BaseBTHomeSensor):
    id = "bthomelux"
    drivers = [{"driver": "ST", "value": 0, "uom": 36}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomePressureNode(_BaseBTHomeSensor):
    id = "bthomepressure"
    drivers = [{"driver": "ST", "value": 0, "uom": 118}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomeAngleNode(_BaseBTHomeSensor):
    id = "bthomeangle"
    drivers = [{"driver": "ST", "value": 0, "uom": 14}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomePercentNode(_BaseBTHomeSensor):
    id = "bthomepercent"
    drivers = [{"driver": "ST", "value": 0, "uom": 51}]

    def update_from_status(self, s):
        if s.get("value") is not None:
            self.setDriver("ST", float(s["value"]), report=True)


class BTHomeGenericNode(_BaseBTHomeSensor):
    id = "bthomegeneric"
    drivers = [{"driver": "ST", "value": 0, "uom": 56}]

    def update_from_status(self, s):
        v = s.get("value")
        if isinstance(v, bool):
            v = 1 if v else 0
        if isinstance(v, (int, float)):
            self.setDriver("ST", float(v), report=True)
