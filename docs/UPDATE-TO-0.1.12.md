# Update to 0.1.12

Version 0.1.12 changes the names of all three installed profile files. A clean
delete and reinstall is required; replacing the source over an existing plugin
may leave the old profile files in IoX.

1. Set the Local-store Profile Version to `0.1.12`.
2. Set the Local-store purchase-option Version to `0.1.12`.
3. Delete the installed ShellyLocal plugin instance.
4. Reboot eisy so the previous profile/node-property cache is released.
5. Install ShellyLocal 0.1.12 into the desired slot.
6. For the first test, leave `manual_ips` empty and start the plugin.
7. Close the IoX Admin Console if it is open, then reopen it.
8. Force-close UD Mobile, reopen it, and synchronize.
9. Only after a successful controller-only sync, enter one Shelly IP, restart,
   run Discover, and synchronize again.

This two-stage test separates profile synchronization from device discovery.
