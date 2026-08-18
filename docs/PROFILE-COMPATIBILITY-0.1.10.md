# UD Mobile / IoX Profile Compatibility Notes — 0.1.10

This release audits the static PG3x profile against the Python node drivers.

Fixes include:

- `shellycontroller.ST`
  - Python: UOM 78
  - nodedef/editor: UOM 78
  - values: 0/100/101

- `shellydevice.GV2` (Uptime)
  - corrected from UOM 44 (minute) to UOM 57 (second)

- `shellydevice.GV3` (Free RAM KB)
  - changed from UOM 25 index (0-255) to UOM 56 raw integer

- `shellydevice.GV5` (Firmware numeric)
  - changed from UOM 25 index (0-255) to UOM 56 raw integer

- Generic/raw numeric fields now use UOM 56 with matching raw-value editors.

UDI documentation states that node drivers should match the statuses in the nodedef profile. UD Mobile also performs error checking differently than the Admin Console, which is why these inconsistencies can surface during mobile synchronization even if the Admin Console displays the nodes.
