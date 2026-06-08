# Xibo CMS CLI Installer and Manager

This repository contains a modular Command Line Interface (CLI) tool to install, run, and manage Xibo CMS on macOS and Ubuntu using Docker. 

The repository contains only the tool source code. It downloads the official Xibo configuration files dynamically at runtime during the installation step.

## Prerequisites

- Docker and Docker Compose
- Python 3

## Installation

To deploy the tool and download Xibo CMS:

1. Clone or copy this repository to your target machine.
2. Run the bootstrap installation script:

   **On Ubuntu / Linux:**
   ```bash
   sudo ./install.sh
   ```

   **On macOS:**
   ```bash
   ./install.sh
   ```

The script will verify system dependencies, download the official Xibo CMS release, apply ARM64 patches if running on an ARM-based processor, generate a secure random database password, and launch the container stack.

## Usage

Manage Xibo CMS using the `xibo` CLI. The installer automatically creates a global symlink in `/usr/local/bin/xibo` so you can execute the command from any directory on the system:

```bash
xibo
```

If the global symlink is not set up, you can run it directly from the repository root folder:
```bash
./xibo
```

Alternatively, use direct subcommands for automation or scripting:

### Service Lifecycle & Setup Controls

- Install/Configure Xibo CMS: `xibo install`
- Start services: `xibo start`
- Stop services: `xibo stop`
- Restart services: `xibo restart`
- Inspect active container health: `xibo status`
- Stream service logs: `xibo logs [service] [-f]` (e.g. `xibo logs -f` or `xibo logs web`)
- Upgrade Xibo CMS version: `xibo upgrade [version]` (e.g. `xibo upgrade 4.4.3`)
- Uninstall and delete Xibo data: `xibo uninstall`

### Database Operations

- Drop into MySQL terminal shell inside container: `xibo db shell`
- View database credentials and connection guide: `xibo db info`
- Export database SQL dump backup: `xibo db backup [-f file.sql]`
- Import database SQL dump backup: `xibo db restore file.sql`

## Logs

Detailed installation logs are written to `xibo-install.log` in the installation directory.
