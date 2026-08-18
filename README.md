# ShellyLocal PG3x 0.1.13

ShellyLocal is a local-LAN Shelly integration for Universal Devices eisy/IoX.
Version 0.1.13 is built from 0.1.12 and adds a conservative **PG3x Dynamic
Profiles** layer while retaining the complete 0.1.12 static XML profile as a
fallback.

## What 0.1.13 changes

- Uses the current `udi_interface` JSON profile APIs when the installed PG3x
  supports them.
- Reads the installed profile with `getJsonProfile()` and adds capability-specific
  node definitions with `updateJsonProfile()`.
- A dynamic component node exposes only the optional telemetry fields actually
  present in the Shelly component status at discovery time.
- Control-related statuses (brightness, RGB/RGBW channels, color temperature,
  cover position) are deliberately retained so their IoX command `init`
  relationships remain stable for UD Mobile.
- Keeps the 0.1.12 static XML node definitions as the bootstrap/fallback profile.
  If JSON dynamic profiles are unavailable or rejected, the plugin continues
  with the static profile instead of failing discovery.
- Registers PG3x event callbacks before `ready()` and waits for `CONFIGDONE`
  before profile initialization and device discovery.
- Uses `getNodesFromDb()` after initial configuration so rediscovered nodes can
  retain their saved PG3x/IoX names while replacing generic startup objects with
  the proper Shelly Python node class.
- Uses deterministic dynamic node-definition IDs so equal Shelly capability
  signatures share one definition and can be recreated consistently after a
  restart.

## Dynamic profile example

A Shelly switch that reports only `output` can be represented as only:

- Output

A metering switch that reports the complete 0.1.12 switch schema can expose:

- Output
- Active Power
- Voltage
- Current
- Energy

This avoids publishing empty telemetry fields on hardware that does not provide
those measurements.

## Compatibility / fallback

0.1.13 requests `udi_interface>=3.4.7`. Dynamic profile updates require a PG3x
release that supports `updateJsonProfile()`. The plugin checks availability at
runtime. If the JSON profile cannot be obtained or updated, it logs the reason
and uses the packaged static profile.

For troubleshooting only, dynamic profiles can be disabled with the optional
custom parameter:

```json
{
  "dynamic_profiles": "false"
}
```

A restart is recommended after changing this advanced option.

## Existing 0.1.12 functionality retained

- physical Shelly parent nodes
- Wi-Fi RSSI / generation / uptime / free RAM / authentication state
- switch and input channels
- dimmers
- RGB / RGBW / CCT
- covers
- PM1 / EM1 metering
- BLU / BTHome support
- Shelly WebSocket real-time updates
- safe printable IoX node names
- UD Mobile command/status `init` mappings

## First test recommendation

For the first 0.1.13 test, use a clean plugin installation and initially leave
`manual_ips` blank. Confirm the controller alone synchronizes with UD Mobile.
Then add one known Shelly IP to `manual_ips`, restart/run Discover, and inspect
the PG3x log for either:

```text
Dynamic profiles enabled
```

or the explicit static-fallback message.

See:

- `docs/DYNAMIC-PROFILES-0.1.13.md`
- `docs/UPDATE-TO-0.1.13.md`
- `docs/TEST-PLAN.md`
- `GITHUB-AND-PG3X-INSTALL.md`
