# Update to 0.1.10

A clean install is recommended because this release changes profile/editor definitions.

1. Update the Local-store plugin entry to Profile Version `0.1.10`.
2. Update the Local-store purchase-option Version to `0.1.10`.
3. Delete the currently installed ShellyLocal plugin.
4. Reinstall ShellyLocal from the Local Plugin Store.
5. Re-enter the custom parameters / manual IPs.
6. Restart ShellyLocal.
7. Open IoX Admin Console and run Discover.
8. Close and reopen the IoX Admin Console after the profile installs.
9. Fully force-close UD Mobile and reopen it.
10. In UD Mobile go to Settings/Accounts -> Controllers and run Synchronize.

If synchronization still stops at `Getting family node server`, capture the UD Mobile app version/platform and plugin log around the synchronization time. The next diagnostic step would be to isolate a specific node definition or family relationship.
