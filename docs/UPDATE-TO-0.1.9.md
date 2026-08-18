# Update to 0.1.9

IMPORTANT: this release fixes the primary relationship stored in IoX. A clean reinstall is required.

1. Unzip this package.
2. Replace the GitHub repository contents, preserving the folder structure.
3. Commit to `main`.
4. In PG3x Developer -> List My Plugins:
   - set Profile Version to `0.1.9`
   - set purchase-option Version to `0.1.9`
5. Keep Installation URL:
   `https://github.com/steveleetophat/ShellyLocal-PG3x.git`
6. Keep Branch `main`.
7. Save/submit the Local store entry.
8. DELETE the currently installed ShellyLocal plugin.
9. Reinstall ShellyLocal from the Local store.
10. Close and reopen IoX Admin Console after installation.
11. Re-enter `manual_ips`, restart, and Discover.

Do not merely restart the old install. IoX stores the primary-node relationship when nodes are created, so the old 0.1.8 nodes would remain incorrectly grouped.
