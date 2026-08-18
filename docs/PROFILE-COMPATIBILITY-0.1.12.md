# UD Mobile / IoX Profile Compatibility Notes — 0.1.12

The 0.1.11 controller-only test still caused UD Mobile to close or hang while it
displayed `Getting family Node Server`. With no discovered Shelly devices, the
device RPC responses and device-node status values cannot be the trigger.

Version 0.1.12 therefore corrects profile-package issues present before any
device is discovered:

- `profile/nodedef/nodedefs.xml` uses the canonical node-definition filename.
- `profile/editor/editors.xml` uses the canonical editor filename.
- `profile/nls/en_us.txt` uses the canonical English NLS filename.
- Controller device count uses raw numeric UOM 56 instead of enumerated index
  UOM 25.
- Shelly hardware generation also uses raw numeric UOM 56.

The validation suite checks the controller independently, then validates every
Python driver against its nodedef editor/UOM, every command against its Python
handler, every value-taking command against an existing `init` status, all NLS
labels, canonical filenames, and version metadata.
