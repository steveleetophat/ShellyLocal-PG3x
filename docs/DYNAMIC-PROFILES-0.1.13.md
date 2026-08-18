# Dynamic Profiles — ShellyLocal 0.1.13

## Design

0.1.13 uses a hybrid profile architecture:

1. The packaged XML profile is always present as the bootstrap and fallback.
2. After PG3x sends its initial configuration, the plugin obtains the installed
   JSON profile.
3. When a Shelly component is discovered, the plugin compares the fields that
   component reports with the static Python/node-definition drivers.
4. If optional telemetry fields are absent, it clones the static node definition,
   removes only those optional statuses, assigns a deterministic dynamic ID, and
   sends the new definition through the PG3x JSON-profile update API.
5. The plugin waits for PG3x to acknowledge that update before adding a node that
   uses the new node-definition ID.
6. If any dynamic step fails, the static 0.1.13 node definition is used.

## Why the first implementation is conservative

0.1.13 dynamically trims telemetry, not command semantics. Statuses that serve as
command initialization values remain present. Examples include brightness, RGB
channels, RGBW white, CCT color temperature, and cover position.

This protects the command/status relationships added in 0.1.11 for UD Mobile
compatibility while still reducing irrelevant meter fields.

## Dynamic telemetry currently considered

- `switch`: power, voltage, current, accumulated energy
- `pm1`: voltage, current, frequency, accumulated energy
- `rgbw`: power, voltage, current
- `cct`: power, voltage, current
- `cover`: power
- `em1`: voltage, current, frequency, power factor

`input`, `light`, and `rgb` currently have no optional telemetry in the 0.1.12
schema, so they normally continue to use their static node definitions.

## Deterministic IDs

The dynamic node-definition ID is derived from the base node-definition ID plus
its ordered driver list. Devices with the same schema therefore reuse the same
node definition instead of creating one profile entry per physical device.

## Restart reconciliation

PG3x restores nodes as generic objects before the plugin has recreated its custom
Python classes. 0.1.13 reads the startup DB snapshot and, when each configured
Shelly is rediscovered, calls `addNode()` with the correct Shelly class at the
same node address. Saved names are reused from the PG3x DB snapshot.

## Fallback behavior

If the PG3x JSON profile API is unavailable, returns an unexpected schema, times
out, or rejects an update, discovery continues using the complete static XML
profile. This is intentional; dynamic profiles are an enhancement, not a single
point of failure.
