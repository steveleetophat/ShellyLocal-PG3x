# Configuration

ShellyLocal is designed to work locally without Shelly Cloud.

## manual_ips

Optional list of local Shelly IP addresses.

Examples:

```text
192.168.1.51
```

or:

```text
192.168.1.51,192.168.1.52,192.168.1.80
```

Use this when multicast/mDNS discovery is unavailable.

## username

Optional local Shelly authentication username.

## password

Optional local Shelly authentication password.

## rpc_timeout

Default:

```text
3.5
```

## discovery_seconds

Default:

```text
4
```

## Network Requirements

The eisy must be able to reach the Shelly devices on their local IP addresses over HTTP.

For automatic discovery, mDNS/multicast must pass between the eisy and Shelly devices.

## Beta Limitation

Version 0.1.13 uses one optional username/password pair for all Shelly devices.

Per-device credentials can be added in a later release.


## Dynamic Profiles

Dynamic Profiles are enabled automatically when supported by PG3x. The normal custom-parameter JSON does not need to change.

For diagnostic comparison only, add `"dynamic_profiles": "false"` and restart the plugin to force the static profile path.
