"""Dynamic IoX profile support for ShellyLocal 0.1.13.

The static XML profile remains the bootstrap/fallback profile.  When PG3x
supports JSON profile updates, this module clones the installed static node
definition and removes telemetry statuses that the discovered Shelly component
does not report.  The resulting node definition ID is deterministic for a
capability signature, so devices with the same capabilities share one dynamic
node definition and restarts recreate the same IDs.

This intentionally does *not* dynamically remove control-related statuses in
0.1.13.  For example RGB channel statuses are retained because IoX command
parameters use them as init/status values.  The first dynamic-profile pass is
therefore conservative and UD Mobile oriented.
"""

from __future__ import annotations

import copy
import hashlib
import json
import threading
import time
import udi_interface

LOGGER = udi_interface.LOGGER


class DynamicProfileManager:
    """Create capability-specific nodedefs using PG3x JSON profile APIs."""

    _PREFIX = {
        "switch": "sw",
        "input": "in",
        "light": "lt",
        "pm1": "pm",
        "rgb": "rg",
        "rgbw": "rw",
        "cct": "ct",
        "cover": "cv",
        "em1": "em",
    }

    # Drivers that must stay present because they are the primary status or are
    # also used by command parameters/controls in the static nodedef.
    _REQUIRED = {
        "switch": {"ST"},
        "input": {"ST"},
        "light": {"ST"},
        "pm1": {"ST"},
        "rgb": {"ST", "GV0", "GV1", "GV2"},
        "rgbw": {"ST", "GV0", "GV1", "GV2", "GV3"},
        "cct": {"ST", "GV0"},
        "cover": {"ST"},
        "em1": {"ST"},
    }

    def __init__(self, polyglot, requested=True):
        self.poly = polyglot
        self.requested = bool(requested)
        self.enabled = False
        self.profile = None
        self.nodedefs = {}
        self.dynamic_classes = {}
        self._lock = threading.RLock()
        self._warned = set()

    # ---------- lifecycle ----------
    def initialize(self, retries=3, retry_delay=0.75, required_editor_id=None):
        """Load the installed JSON profile and enable adaptive definitions.

        `getJsonProfile` / `updateJsonProfile` availability is deliberately
        tested at runtime.  If PG3x is older or the profile cannot be parsed,
        ShellyLocal simply continues with the packaged static XML profile.
        """
        if not self.requested:
            LOGGER.info("Dynamic profiles disabled by configuration; using static profile")
            return False

        if not hasattr(self.poly, "getJsonProfile") or not hasattr(self.poly, "updateJsonProfile"):
            LOGGER.warning(
                "Dynamic profile API is not present in this udi_interface; using static profile"
            )
            return False

        last_error = None
        for attempt in range(1, max(1, int(retries)) + 1):
            try:
                profile = self.poly.getJsonProfile({"waitResponse": True})
                if isinstance(profile, str):
                    profile = json.loads(profile)
                nodedef_list = self._find_section(profile, "nodedefs")
                if not isinstance(nodedef_list, list) or not nodedef_list:
                    raise ValueError("PG3x JSON profile did not contain a nodedefs list")

                if required_editor_id:
                    editor_list = self._find_section(profile, "editors")
                    installed_editors = {
                        str(item.get("id"))
                        for item in (editor_list or [])
                        if isinstance(item, dict) and item.get("id")
                    }
                    if required_editor_id not in installed_editors:
                        raise ValueError(
                            f"waiting for 0.1.13 bootstrap profile marker {required_editor_id}"
                        )

                parsed = {
                    str(item.get("id")): copy.deepcopy(item)
                    for item in nodedef_list
                    if isinstance(item, dict) and item.get("id")
                }
                if "shellycontroller" not in parsed:
                    raise ValueError("ShellyLocal bootstrap node definitions are not installed yet")

                self.profile = profile
                self.nodedefs = parsed
                self.enabled = True
                LOGGER.info(
                    "Dynamic profiles enabled; loaded %d installed node definition(s)",
                    len(self.nodedefs),
                )
                return True
            except Exception as exc:
                last_error = exc
                LOGGER.warning(
                    "Dynamic profile initialization attempt %d/%d failed: %s",
                    attempt,
                    max(1, int(retries)),
                    exc,
                )
                if attempt < max(1, int(retries)):
                    time.sleep(float(retry_delay))

        self.enabled = False
        LOGGER.warning(
            "Dynamic profiles unavailable; continuing safely with the 0.1.13 static profile fallback: %s",
            last_error,
        )
        return False

    # ---------- public node-class selection ----------
    def class_for_component(self, base_class, component_type, status):
        """Return base_class or a dynamic subclass matching reported fields."""
        if not self.enabled or not self.requested:
            return base_class

        base_id = str(getattr(base_class, "id", "") or "")
        if not base_id or base_id not in self.nodedefs:
            self._log_once(
                ("missing-template", base_id),
                "No JSON nodedef template for %s; using static class",
                base_id,
            )
            return base_class

        allowed = self._driver_ids_for_status(base_class, component_type, status or {})
        base_driver_ids = [d.get("driver") for d in getattr(base_class, "drivers", [])]
        base_driver_ids = [d for d in base_driver_ids if d]

        # No benefit in creating another nodedef if all static fields apply.
        if allowed == base_driver_ids:
            return base_class

        signature = f"{base_id}|{','.join(allowed)}"
        digest = hashlib.sha1(signature.encode("utf-8")).hexdigest()[:8]
        dyn_id = f"d{self._PREFIX.get(component_type, 'sh')}{digest}"[:14]
        cache_key = (base_class, dyn_id)

        with self._lock:
            cached = self.dynamic_classes.get(cache_key)
            if cached is not None:
                return cached

            if not self._ensure_nodedef(base_id, dyn_id, allowed):
                return base_class

            allowed_set = set(allowed)
            filtered_drivers = [
                copy.deepcopy(driver)
                for driver in getattr(base_class, "drivers", [])
                if driver.get("driver") in allowed_set
            ]

            cls_name = f"{base_class.__name__}_{dyn_id}"
            dyn_class = type(
                cls_name,
                (base_class,),
                {
                    "id": dyn_id,
                    "drivers": filtered_drivers,
                    "__module__": base_class.__module__,
                    "dynamic_profile_base_id": base_id,
                },
            )
            self.dynamic_classes[cache_key] = dyn_class
            LOGGER.info(
                "Dynamic nodedef %s selected from %s with drivers %s",
                dyn_id,
                base_id,
                ",".join(allowed),
            )
            return dyn_class

    # ---------- capability detection ----------
    def _driver_ids_for_status(self, base_class, component_type, status):
        ordered = [d.get("driver") for d in getattr(base_class, "drivers", []) if d.get("driver")]
        required = set(self._REQUIRED.get(component_type, set()))
        include = set(required)
        s = status if isinstance(status, dict) else {}

        def has(*keys):
            return any(key in s for key in keys)

        if component_type == "switch":
            if has("apower", "power"):
                include.add("GV0")
            if has("voltage"):
                include.add("GV1")
            if has("current"):
                include.add("GV2")
            if "aenergy" in s:
                include.add("GV3")

        elif component_type == "pm1":
            if has("voltage"):
                include.add("GV0")
            if has("current"):
                include.add("GV1")
            if has("freq"):
                include.add("GV2")
            if "aenergy" in s:
                include.add("GV3")

        elif component_type == "rgbw":
            if has("apower", "power"):
                include.add("GV4")
            if has("voltage"):
                include.add("GV5")
            if has("current"):
                include.add("GV6")

        elif component_type == "cct":
            if has("apower", "power"):
                include.add("GV1")
            if has("voltage"):
                include.add("GV2")
            if has("current"):
                include.add("GV3")

        elif component_type == "cover":
            if has("apower", "power"):
                include.add("GV0")

        elif component_type == "em1":
            if has("voltage"):
                include.add("GV0")
            if has("current"):
                include.add("GV1")
            if has("freq"):
                include.add("GV2")
            if has("pf"):
                include.add("GV3")

        # input/light/rgb currently have no optional telemetry in the 0.1.12
        # static model, so their ordered list remains unchanged.
        if component_type in ("input", "light", "rgb"):
            include.update(ordered)

        # Preserve order exactly as the Python class/static nodedef declares it.
        selected = [driver_id for driver_id in ordered if driver_id in include]
        return selected or ordered

    # ---------- profile manipulation ----------
    def _ensure_nodedef(self, base_id, dyn_id, allowed_driver_ids):
        if dyn_id in self.nodedefs:
            return True

        template = self.nodedefs.get(base_id)
        if not isinstance(template, dict):
            return False

        clone = copy.deepcopy(template)
        clone["id"] = dyn_id
        # XML bootstrap defs all include nls. If a JSON conversion omitted it,
        # keeping the base NLS key prevents generated IDs from losing labels.
        clone.setdefault("nls", base_id)

        filtered = self._filter_statuses(clone, set(allowed_driver_ids))
        if not filtered:
            self._log_once(
                ("status-shape", base_id),
                "Could not safely identify/filter the JSON status list for %s; using static nodedef",
                base_id,
            )
            return False

        try:
            response = self.poly.updateJsonProfile(
                {"nodedefs": [clone]},
                {"waitResponse": True},
            )
            if response is None:
                raise RuntimeError("PG3x returned no completion response")
            if isinstance(response, dict) and response.get("success") is False:
                raise RuntimeError(response.get("message") or "PG3x rejected profile update")

            self.nodedefs[dyn_id] = clone
            LOGGER.info(
                "Installed dynamic nodedef %s (base=%s, drivers=%s)",
                dyn_id,
                base_id,
                ",".join(allowed_driver_ids),
            )
            return True
        except Exception as exc:
            self._log_once(
                ("update-failed", dyn_id),
                "Dynamic nodedef %s update failed; using static %s instead: %s",
                dyn_id,
                base_id,
                exc,
            )
            return False

    @classmethod
    def _filter_statuses(cls, nodedef, allowed):
        """Filter a nodedef's sts array while tolerating JSON wrapper variants."""
        if not isinstance(nodedef, dict) or "sts" not in nodedef:
            return False

        sts = nodedef.get("sts")
        if isinstance(sts, list):
            ids = [item.get("id") for item in sts if isinstance(item, dict)]
            if not ids:
                return False
            nodedef["sts"] = [
                item for item in sts
                if not isinstance(item, dict) or item.get("id") in allowed
            ]
            remaining = {
                item.get("id") for item in nodedef["sts"] if isinstance(item, dict)
            }
            return allowed.issubset(remaining)

        if isinstance(sts, dict):
            # Some serializers wrap status elements under st/status/statuses.
            for key in ("st", "status", "statuses", "items"):
                value = sts.get(key)
                if isinstance(value, list):
                    ids = [item.get("id") for item in value if isinstance(item, dict)]
                    if not ids:
                        continue
                    sts[key] = [
                        item for item in value
                        if not isinstance(item, dict) or item.get("id") in allowed
                    ]
                    remaining = {
                        item.get("id") for item in sts[key] if isinstance(item, dict)
                    }
                    return allowed.issubset(remaining)

        return False

    @classmethod
    def _find_section(cls, obj, key, depth=0):
        """Find a named list in the PG3x profile response without assuming wrapper keys."""
        if depth > 6:
            return None
        if isinstance(obj, dict):
            value = obj.get(key)
            if isinstance(value, list):
                return value
            for child in obj.values():
                result = cls._find_section(child, key, depth + 1)
                if result is not None:
                    return result
        elif isinstance(obj, list):
            for child in obj:
                result = cls._find_section(child, key, depth + 1)
                if result is not None:
                    return result
        return None

    def _log_once(self, key, message, *args):
        with self._lock:
            if key in self._warned:
                return
            self._warned.add(key)
        LOGGER.warning(message, *args)
