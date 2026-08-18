# Update to 0.1.11

A clean install is required because this release changes nodedef status lists,
editor UOMs, and command-to-status relationships.

1. Update the Local-store plugin entry Profile Version to `0.1.11`.
2. Update the Local-store purchase-option Version to `0.1.11`.
3. Delete the installed ShellyLocal plugin instance.
4. Install ShellyLocal 0.1.11 into the desired slot.
5. Re-enter `manual_ips` and any Shelly credentials.
6. Start the plugin and run Discover.
7. Close and reopen the IoX Admin Console so it loads the new profile.
8. Fully force-close and reopen UD Mobile.
9. In UD Mobile, synchronize the controller.

Reinstalling is important: IoX can retain the prior node/property database when
only the source files are replaced, which can leave UD Mobile compiling stale
0.1.10 relationships.

If the app still closes during sync, record:

- iOS or Android
- UD Mobile version
- IoX firmware version
- PG3x version
- the exact synchronization step displayed immediately before the app closes
- the ShellyLocal log from the same time
