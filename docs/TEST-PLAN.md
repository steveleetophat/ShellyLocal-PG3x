# ShellyLocal 0.1.13 Test Plan

Version 0.1.13 should be tested in two stages so controller/profile synchronization
is separated from Shelly device discovery.

## 1. Store / Install

1. Set both the Local-store Profile Version and Free/Perpetual Version to `0.1.13`.
2. Upload the 0.1.13 repository contents to the GitHub `main` branch.
3. For the first dynamic-profile test, delete the previous test instance and install
   0.1.13 cleanly into a test slot.
4. Start at INFO log level; use DEBUG if anything fails.

## 2. Controller-only UD Mobile test

1. Leave `manual_ips` blank.
2. Start ShellyLocal.
3. Confirm the PG3x log shows the runtime started and either:
   - `Dynamic profiles enabled`, or
   - an explicit `static profile fallback` reason.
4. Close/reopen IoX Admin Console.
5. Force-close/reopen UD Mobile and synchronize.
6. Verify synchronization completes with only the Shelly Local controller.

## 3. One-device discovery test

1. Put one known Shelly IP in `manual_ips`.
2. Restart ShellyLocal or press Discover.
3. Verify one physical Shelly parent appears.
4. Verify the expected child component node(s) appear.
5. Check the log for a line such as `Installed dynamic nodedef ...` when the
   hardware reports fewer optional telemetry fields than the static definition.

## 4. Relay / control test

1. Turn a switch node ON from IoX and verify the physical relay turns ON.
2. Turn it OFF and verify it turns OFF.
3. Operate it from Shelly's web/app interface and verify WebSocket status returns
   promptly to IoX.

## 5. Dynamic telemetry test

Use at least two useful examples if available:

- a non-metering or limited-metering component: verify unsupported telemetry is
  not shown when a dynamic nodedef is selected;
- a fully metered component: verify Power, Voltage, Current, Frequency/Energy as
  applicable remain available.

Also verify the physical Shelly parent node still reports applicable Wi-Fi RSSI,
generation, uptime, free RAM, and authentication state.

## 6. Command/init compatibility test

For dimmer/RGB/RGBW/CCT/Cover nodes:

1. Open the adjustable controls in IoX Admin Console and UD Mobile.
2. Verify the current status initializes the slider/value.
3. Change the value and verify the Shelly responds.
4. Synchronize UD Mobile again.

0.1.13 intentionally does not dynamically remove control-related statuses used by
these command `init` relationships.

## 7. Restart reconciliation test

1. Rename at least one Shelly component in IoX.
2. Restart the plugin.
3. Verify the same node address returns and the saved name is retained.
4. Reboot eisy when convenient and repeat.
5. Verify nodes are recreated as their Shelly classes and status refresh resumes.

## 8. Static fallback comparison

If troubleshooting, add:

```json
{
  "dynamic_profiles": "false"
}
```

Restart and rediscover. Verify the plugin continues using the packaged static
profile. Remove the option or set it to true to re-enable dynamic profiles.

## 9. Capture if something fails

Capture:

- eisy firmware / IoX version
- PG3x version
- Shelly model and firmware
- custom parameters with password removed
- PG3x log from plugin startup through discovery
- whether the log said dynamic profiles enabled or static fallback
- the node-definition ID shown/stored for the affected component if available
- exact point where UD Mobile synchronization stops
