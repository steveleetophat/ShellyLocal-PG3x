# Update to 0.1.6

1. Unzip this build.
2. Replace the GitHub repository contents with these files, preserving all folders.
3. Commit to `main`.
4. In PG3x Developer -> List My Plugins, edit the Local store entry.
5. Change Profile Version to `0.1.6`.
6. Change the purchase-option Version to `0.1.6`.
7. Keep Installation URL:
   `https://github.com/steveleetophat/ShellyLocal-PG3x.git`
8. Keep Branch:
   `main`
9. Save/submit the Local store entry.
10. Delete the currently installed ShellyLocal plugin and reinstall it from the Local store.
11. Close and reopen IoX Admin Console after the profile installs.
12. Put a Bluetooth-capable Shelly gateway IP in `manual_ips`.
13. Restart and run normal Discover.
14. If BLU devices are already registered on that gateway, they should appear automatically.
15. To scan for new BLU devices, run `Discover BLU Devices` from the Shelly Local controller.

### Notes

Shelly documents BTHome dynamic components as a preview API. It is supported only on compatible Shelly generations/modes with Bluetooth enabled.

For encrypted BLU devices, configure the device/encryption key in Shelly first. ShellyLocal 0.1.6 will then expose the registered BTHome components.
