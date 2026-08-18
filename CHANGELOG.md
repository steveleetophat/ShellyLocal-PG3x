# Changelog

## 0.1.13 — August 18, 2026
- Built from ShellyLocal 0.1.12.
- Added a conservative PG3x Dynamic Profiles layer using the JSON profile API.
- Capability-specific node definitions can omit unsupported optional telemetry while preserving command/init statuses.
- Dynamic node-definition IDs are deterministic and shared by devices with the same driver signature.
- Retained the full 0.1.12 XML profile as a bootstrap/static fallback.
- Added runtime fallback when dynamic profile retrieval or update is unavailable or rejected.
- Moved profile/document initialization behind `CONFIGDONE` and registers callbacks before `ready()`.
- Added PG3x startup DB snapshot/reconciliation so rediscovered nodes reuse saved names and replace generic startup objects with Shelly classes.
- Raised the Python interface dependency to `udi_interface>=3.4.7`.
- Added dynamic-profile and 0.1.13 update/test documentation.

## 0.1.12 — August 17, 2026
- Renamed the profile files to the canonical PG3x names `nodedefs.xml`,
  `editors.xml`, and `en_us.txt`.
- Changed the controller device count from enumerated index UOM 25 to raw
  numeric UOM 56.
- Changed Shelly hardware generation from enumerated index UOM 25 to raw
  numeric UOM 56.
- Added controller-only profile validation because UD Mobile failed even when
  the plugin had no discovered Shelly devices.
- Retains the command/status `init` mappings, uptime-in-hours conversion,
  optional-field cleanup, Wi-Fi RPC casing fix, and safe node names from 0.1.11.

## 0.1.11 — August 17, 2026
- Added the missing command-to-status `init` mappings used by UD Mobile for
  brightness, RGB/RGBW channels, color temperature, and cover position.
- Converted device uptime from seconds (UOM 57) to hours (UOM 20), rounded to
  two decimal places.
- Removed the non-universal parent-device temperature status.
- Removed the synthetic numeric firmware status; the real firmware string
  remains available in plugin logging and internal metadata.
- Retained only directly reported parent-device health values: online state,
  Wi-Fi signal, hardware generation, uptime, free RAM, and authentication state.
- Corrected the case-sensitive Shelly RPC method from `Wifi.GetStatus` to
  `WiFi.GetStatus`, allowing the Wi-Fi signal value to populate.
- Sanitized device and component names to printable ASCII and a maximum of 64
  characters to avoid unsupported name data during mobile synchronization.
- Revalidated all Python driver, nodedef, editor, command, and NLS mappings.

## 0.1.10 — August 17, 2026
- UD Mobile synchronization compatibility/stability pass.
- Fixed controller `ST` UOM mismatch between Python (previously percent/UOM 51) and profile (On/Off/UOM 78).
- Controller online status now uses 100 for On instead of 1.
- Corrected uptime from UOM 44 (minutes) to UOM 57 (seconds).
- Moved Free RAM and firmware numeric fields away from UOM 25 index editors limited to 255.
- Added explicit raw integer / raw decimal editors using UOM 56.
- Tightened On/Off editor to valid 0/100/101 values.
- Audited static node definitions for driver/editor consistency.
- Preserves 0.1.9 physical-device grouping, friendly names, multi-channel discovery, WebSocket updates, metering, RGB/RGBW/CCT, Cover, and BLU/BTHome support.

## 0.1.9
- Fixed physical-device primary grouping and friendly names.
