# Complete GitHub + PG3x Installation Instructions

This is the recommended installation procedure for ShellyLocal 0.1.13.

---

# Part 1 — Create the GitHub Repository

## 1. Sign in to GitHub

Go to GitHub and sign in to your account.

## 2. Create a new repository

Create a new repository with a name such as:

```text
ShellyLocal-PG3x
```

Set the repository to:

```text
Public
```

PG3x must be able to clone the repository without logging into your GitHub account.

Do not initialize the repository with a different README, license, or .gitignore if you plan to upload all of the files from this build, because those files are already included.

## 3. Unzip this build on your computer

Open:

```text
ShellyLocal-PG3x-0.1.13.zip
```

Upload the **contents** of the build to the root of the GitHub repository.

The repository root should look like this:

```text
ShellyLocal-PG3x/
├── .gitignore
├── CHANGELOG.md
├── GITHUB-AND-PG3X-INSTALL.md
├── LICENSE
├── POLYGLOT_CONFIG.md
├── README.md
├── install.sh
├── requirements.txt
├── server.json
├── shellylocal-poly.py
├── nodes/
│   ├── __init__.py
│   ├── bthome_nodes.py
│   ├── controller.py
│   ├── device_nodes.py
│   ├── device_primary.py
│   ├── discovery.py
│   ├── dynamic_profile.py
│   ├── rpc.py
│   └── websocket_listener.py
├── profile/
│   ├── editor/
│   │   └── editors.xml
│   ├── nodedef/
│   │   └── nodedefs.xml
│   ├── nls/
│   │   └── en_us.txt
│   └── version.txt
└── docs/
    ├── CONFIGURATION.md
    ├── STORE-FIELDS.md
    ├── TEST-PLAN.md
    └── TROUBLESHOOTING.md
```

There should NOT be another repository-name folder above these files inside GitHub.

## 4. Verify the release branch

Use:

```text
main
```

as the release branch.

For this beta, keep tested/released code on `main`.

If development work is done later, use a separate branch such as:

```text
development
```

PG3x installs the latest commit from the branch entered in the store entry.

---

# Part 2 — Create the PG3x Store Entry

Open the PG3x web interface on the eisy.

Use the Developer menu and choose:

```text
Add New Node Server
```

or the equivalent **Add New Plugin** option in your PG3x version.

For the first test, submit it to the:

```text
Local
```

store.

The Local store allows you to test the plugin before publishing it more broadly.

---

# Part 3 — Enter the Store Information

Use the values in:

```text
docs/STORE-FIELDS.md
```

The most important GitHub fields are:

## Installation URL

Use the public repository URL.

Example:

```text
https://github.com/YOUR-GITHUB-NAME/ShellyLocal-PG3x.git
```

If your PG3x accepts the repository URL without `.git`, that is also normally cloneable. The `.git` form is explicit and recommended here.

## Branch

Enter:

```text
main
```

This tells PG3x which branch contains the release version.

---

# Part 4 — Documentation and License URLs

The PG3x store entry requires generally accessible URLs for documentation and the license.

After the GitHub repository exists, use URLs based on your repository.

Documentation example:

```text
https://github.com/YOUR-GITHUB-NAME/ShellyLocal-PG3x
```

License example:

```text
https://github.com/YOUR-GITHUB-NAME/ShellyLocal-PG3x/blob/main/LICENSE
```

---

# Part 5 — Purchase Option

At least one purchase option is required.

For the beta use:

```text
Version: 0.1.13
Edition: Free
Option Type: Perpetual
Cost: 0
Installation URL: https://github.com/YOUR-GITHUB-NAME/ShellyLocal-PG3x.git
Branch: main
```

---

# Part 6 — Submit to the Local Store

Confirm the selected store is:

```text
Local
```

Then submit the node server/plugin.

After submission:

1. Open the PG3x store.
2. Select the Local store.
3. Find `ShellyLocal`.
4. Install it into an unused slot.
5. Open its details page.
6. Start or restart the plugin.

---

# Part 7 — Configuration

The plugin contains:

```text
POLYGLOT_CONFIG.md
```

PG3x should display that file as configuration help.

The recommended custom parameters are:

```json
{
  "manual_ips": "",
  "username": "",
  "password": "",
  "rpc_timeout": "3.5",
  "discovery_seconds": "4"
}
```

Dynamic profiles are automatic when supported by PG3x; no extra parameter is required.

For the first hardware test, leave authentication blank and enter one known Shelly local IP in:

```text
manual_ips
```

Example:

```text
192.168.1.51
```

Then restart the plugin or run Discover again. Dynamic profiles are automatic when supported by PG3x; no extra parameter is required.

---

# Part 8 — Discover the Shelly Devices

In IoX:

1. Select the `Shelly Local` controller.
2. Press `Discover`.

If your PG3x store entry has **Enable Discovery** checked, PG3x may also display a Discover button on the plugin details page.

Compatible Gen2+ Shelly components should be added as IoX nodes.

---

# Part 9 — First Functional Test

Start with a basic Shelly relay.

1. Turn it ON from IoX.
2. Verify the physical Shelly relay turns on.
3. Turn it OFF from IoX.
4. Turn it ON from the Shelly web interface or Shelly app.
5. Wait up to approximately 10 seconds.
6. Verify IoX changes to ON.

If the Shelly reports power metering, verify Power, Voltage and Current.

See:

```text
docs/TEST-PLAN.md
```

---

# Part 10 — Updating the Plugin

When a corrected build is ready:

1. Upload/commit the updated files to the GitHub repository.
2. Commit them to the `main` branch only when they are ready to be the release version.
3. PG3x will use the latest commit on `main` when the node server is installed/reinstalled.

For experimental code, use a separate `development` branch.

---

# Important UDI Behavior

PG3x does not choose a Git tag or GitHub Release when the Installation URL is a Git repository.

It clones the latest commit from the branch specified in the store entry.

For that reason:

```text
main = released/tested code
development = work in progress
```

is the recommended structure for this project.
