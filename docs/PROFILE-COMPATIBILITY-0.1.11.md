# UD Mobile / IoX Profile Compatibility Notes — 0.1.11

## Command/status relationships

Every command that accepts a value now identifies the status driver that holds
the current value:

- brightness -> `ST`
- red, green, blue -> `GV0`, `GV1`, `GV2`
- RGBW white -> `GV3`
- color temperature -> `GV0`
- cover position -> `ST`

These relationships use the nodedef parameter `init` attribute. They allow UD
Mobile to initialize a control from a real node status instead of encountering
an empty status relation.

## Parent-device health values

The parent Shelly Device definition now contains only values returned directly
by supported Gen2+ RPC calls:

- online state
- Wi-Fi RSSI (`Wifi.GetStatus`)
- generation (`Shelly.GetDeviceInfo`)
- uptime in hours (`Sys.GetStatus` seconds divided by 3600)
- free RAM in KB (`Sys.GetStatus` bytes divided by 1024)
- authentication enabled (`Shelly.GetDeviceInfo`)

The Wi-Fi request now uses Shelly's exact case-sensitive method name,
`WiFi.GetStatus`.

The prior parent-device temperature field was removed because temperature is a
separate hardware-dependent component and is not guaranteed in
`Sys.GetStatus`. The numeric firmware field was also removed because it was a
locally synthesized number rather than the firmware value returned by Shelly.

## Name safety

Discovered device, component, and BLU names are normalized to printable ASCII,
collapsed to single spaces, and limited to 64 characters before being sent to
IoX. This prevents unusual user-entered device names from producing invalid
profile data during mobile synchronization.
