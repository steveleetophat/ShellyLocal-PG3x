import threading
import time
import udi_interface
from zeroconf import Zeroconf, ServiceBrowser, ServiceListener

LOGGER = udi_interface.LOGGER


class ShellyListener(ServiceListener):
    def __init__(self):
        self.lock = threading.Lock()
        self.hosts = {}

    def remove_service(self, zc, type_, name):
        return

    def update_service(self, zc, type_, name):
        self.add_service(zc, type_, name)

    def add_service(self, zc, type_, name):
        try:
            info = zc.get_service_info(type_, name, timeout=2000)
            if not info:
                return

            addresses = info.parsed_addresses()
            if not addresses:
                return

            ip = addresses[0]
            props = {}

            for key, value in (info.properties or {}).items():
                try:
                    props[key.decode()] = value.decode()
                except Exception:
                    pass

            with self.lock:
                self.hosts[ip] = {
                    "name": name,
                    "properties": props
                }

        except Exception as exc:
            LOGGER.debug("mDNS parse failed for %s: %s", name, exc)


def discover_shelly(timeout=4.0):
    listener = ShellyListener()
    zeroconf = Zeroconf()

    # Shelly Gen2+ devices advertise this service.
    ServiceBrowser(zeroconf, "_shelly._tcp.local.", listener)

    try:
        time.sleep(timeout)
        with listener.lock:
            return dict(listener.hosts)
    finally:
        zeroconf.close()
