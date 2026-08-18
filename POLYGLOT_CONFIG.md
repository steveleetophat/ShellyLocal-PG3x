# ShellyLocal 0.1.13 Configuration

## Recommended Custom Parameters

Use this block in PG3x Custom Parameters:

```json
{
  "manual_ips": "",
  "username": "",
  "password": "",
  "rpc_timeout": "3.5",
  "discovery_seconds": "4"
}
```

## manual_ips

Enter one or more local Shelly IP addresses separated by commas. For the first
hardware test, use one known Shelly IP.

Example:

```json
{
  "manual_ips": "192.168.1.50",
  "username": "",
  "password": "",
  "rpc_timeout": "3.5",
  "discovery_seconds": "4"
}
```

For BLU/BTHome support, at least one configured IP must be a compatible Shelly
gateway with Bluetooth/BTHome enabled.

## username / password

Only needed when local authentication is enabled on the Shelly device/gateway.
0.1.13 continues to use one optional credential pair for all configured Shelly
IPs.

## rpc_timeout

Local Shelly JSON-RPC request timeout in seconds. Recommended starting value:

```text
3.5
```

## discovery_seconds

Reserved discovery-window setting retained for store/configuration compatibility.
The current 0.1.13 discovery path is driven by `manual_ips` plus Shelly/BTHome
component discovery on those gateways.

## Dynamic Profiles

Dynamic profiles are enabled automatically when supported by PG3x. No additional
parameter is required.

For diagnostic comparison only, you can add:

```json
{
  "dynamic_profiles": "false"
}
```

Restart the plugin after changing this advanced option.

## Discover BLU Devices

The Shelly Local controller includes `Discover BLU Devices`. It asks configured
Shelly gateways to run a BTHome discovery scan. Registered BTHome components are
then represented as IoX nodes using the existing 0.1.12 BLU/BTHome definitions.
