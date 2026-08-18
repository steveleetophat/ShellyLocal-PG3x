#!/usr/bin/env python3
import sys
import udi_interface
from nodes import ShellyController

LOGGER = udi_interface.LOGGER

if __name__ == "__main__":
    polyglot = None
    try:
        polyglot = udi_interface.Interface([ShellyController])
        polyglot.start()

        # Controller subscribes to PG3x events and adds itself.
        controller = ShellyController(
            polyglot,
            "controller",
            "controller",
            "Shelly Local"
        )

        # Profile/document initialization is handled by the controller after
        # PG3x CONFIGDONE so dynamic-profile requests cannot race initial config.

        polyglot.runForever()

    except (KeyboardInterrupt, SystemExit):
        LOGGER.warning("Shelly Local: stopping")
        if polyglot:
            polyglot.stop()
    except Exception as err:
        LOGGER.error("Shelly Local fatal error: %s", err, exc_info=True)
        if polyglot:
            polyglot.stop()
        sys.exit(1)
