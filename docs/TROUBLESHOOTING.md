# Troubleshooting

## Plugin does not appear in the Local store

Verify:
- the store submission completed,
- the store selection is Local,
- the purchase option exists,
- the Installation URL is the public GitHub repository,
- Branch is `main`.

## Git clone/install failure

Confirm the GitHub repository is:

```text
Public
```

and that the Installation URL points to the repository itself, not to a file inside it.

Recommended form:

```text
https://github.com/YOUR-GITHUB-NAME/ShellyLocal-PG3x.git
```

## Plugin starts but no nodes appear

Add the Shelly's IP to:

```text
manual_ips
```

If manual IP works, local control is functioning and the likely issue is mDNS/multicast discovery.

## Commands fail

Verify the eisy can reach the Shelly locally.

From another computer on the same network, test:

```text
http://SHELLY-IP/shelly
```

If local Shelly authentication is enabled, configure the plugin username/password.

## Configuration help does not appear

Confirm this file exists at repository root:

```text
POLYGLOT_CONFIG.md
```

The plugin explicitly calls `setCustomParamsDoc()` during startup.

## Profile or node names do not update

The plugin explicitly calls `updateProfile()` at startup.

After updating/reinstalling:
1. restart the plugin,
2. restart the IoX Admin Console.

## Status is not instantaneous

Version 0.1.13 retains the 10-second HTTP polling interval as a fallback/complement to WebSocket updates.

A future version can use Shelly WebSocket notifications for faster event-driven updates.
