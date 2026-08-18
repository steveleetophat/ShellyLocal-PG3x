# Update to 0.1.5

1. Unzip this build.
2. Replace the GitHub repository contents while preserving the folder structure.
3. Commit the changes to `main`.
4. In PG3x Developer -> List My Plugins, edit your Local store entry.
5. Change Profile Version to `0.1.5`.
6. Change the purchase-option version to `0.1.5`.
7. Keep Installation URL:
   `https://github.com/steveleetophat/ShellyLocal-PG3x.git`
8. Keep Branch:
   `main`
9. Save/submit the Local store entry.
10. Delete the currently installed Shelly plugin and reinstall it from the Local store.
11. Reopen IoX Admin Console.
12. Configure `manual_ips`.
13. If Shelly local authentication is enabled, enter username `admin` and the local Shelly password.
14. Restart the plugin and press Discover.
15. Test by changing a relay/dimmer from the Shelly app or local web interface. IoX should normally update almost immediately.

In the plugin log, successful real-time registration appears as:
`Shelly WebSocket subscribed for notifications: <IP>`
