# Update to ShellyLocal 0.1.13

0.1.13 is based on 0.1.12 and introduces PG3x Dynamic Profiles plus a revised
startup/restart lifecycle.

## Local Store fields

1. Set the Local-store **Profile Version** to `0.1.13`.
2. Set the Free/Perpetual purchase-option **Version** to `0.1.13`.
3. Keep the installation URL pointed at the same GitHub repository and branch
   (`main`) after uploading the 0.1.13 files.

## Recommended first test

Because this release changes how node-definition IDs can be assigned, use a clean
installation for the first test:

1. Back up IoX/PG3x.
2. Delete the prior ShellyLocal test instance.
3. Install 0.1.13 into the desired test slot.
4. Leave `manual_ips` blank initially.
5. Start the plugin and inspect the PG3x log.
6. Close/reopen IoX Admin Console and synchronize UD Mobile with only the
   ShellyLocal controller present.
7. Add one known Shelly IP to `manual_ips`.
8. Restart the plugin or press Discover.
9. Verify the physical Shelly parent and component nodes appear.
10. Inspect the log for `Dynamic profiles enabled` and any `Installed dynamic
    nodedef ...` lines.
11. Synchronize UD Mobile again.
12. Test ON/OFF and applicable meter/status values.

## Static fallback test

If you need to compare behavior, temporarily add:

```json
{
  "dynamic_profiles": "false"
}
```

Restart and repeat discovery. Remove the parameter (or set it to `true`) to
restore automatic dynamic profiles.
