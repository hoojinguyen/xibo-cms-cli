import os
import shutil
import platform
import subprocess
import secrets
import string
from src.utils import log_info, log_warn, log_error, log_step, get_install_dir, run_command, Colors

XIBO_VERSION = "4.4.2"
ARCHIVE_URL = f"https://github.com/xibosignage/xibo-cms/releases/download/{XIBO_VERSION}/xibo-docker.tar.gz"

def check_docker_installed():
    """Verifies that docker is installed and running."""
    try:
        run_command(["docker", "--version"], capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise RuntimeError("Docker is not installed or not in PATH. Please run install.sh first.")
    
    try:
        # Check if docker daemon is running
        run_command(["docker", "info"], capture_output=True)
    except subprocess.CalledProcessError:
        raise RuntimeError(
            "Docker daemon is not running. Please start Docker (e.g. sudo systemctl start docker, or open Docker Desktop on macOS)."
        )

def print_installation_report(reports):
    """Prints a styled summary of all installation step outcomes."""
    print(f"\n{Colors.BOLD}===================================================={Colors.NC}")
    print(f"{Colors.BOLD}            Xibo CMS Installation Report{Colors.NC}")
    print(f"{Colors.BOLD}===================================================={Colors.NC}")
    
    any_failed = False
    for step_name, status, details in reports:
        if status == "SUCCESS":
            status_text = f"{Colors.GREEN}[SUCCESS]{Colors.NC}"
        elif status == "SKIPPED":
            status_text = f"{Colors.YELLOW}[SKIPPED]{Colors.NC}"
        else:
            status_text = f"{Colors.RED}[FAILED]{Colors.NC}"
            any_failed = True
            
        # Format padding for color code offsets
        print(f"  {status_text:<19} {step_name}")
        if details:
            print(f"      Note: {Colors.CYAN}{details}{Colors.NC}")
            
    print(f"{Colors.BOLD}===================================================={Colors.NC}")
    
    if any_failed:
        log_error("Installation failed. Please review the trace and 'xibo-install.log' for details.")
    else:
        log_info("Xibo CMS installation completed successfully. Service is now active!")

def run_installation():
    """Main function that orchestrates the installation steps with reporting."""
    install_dir = get_install_dir()
    log_step(f"Starting Xibo CMS installation in {install_dir}")
    
    reports = []
    
    try:
        # 1. Docker Daemon Check
        try:
            check_docker_installed()
            reports.append(("Docker Daemon Check", "SUCCESS", "Docker is running"))
        except Exception as e:
            reports.append(("Docker Daemon Check", "FAILED", str(e)))
            raise e
            
        # 2. Workspace Directories & Download/Extract Release
        os.makedirs(install_dir, exist_ok=True)
        os.chdir(install_dir)
        tarball_path = os.path.join(install_dir, "xibo-docker.tar.gz")
        
        if not os.path.exists(os.path.join(install_dir, "config.env.template")):
            try:
                log_info(f"Downloading Xibo CMS v{XIBO_VERSION}...")
                run_command(["curl", "-L", "-o", tarball_path, ARCHIVE_URL])
                
                log_info("Extracting Xibo CMS archive...")
                run_command(["tar", "-zxf", tarball_path, "--strip-components=1"])
                
                if os.path.exists(tarball_path):
                    os.remove(tarball_path)
                reports.append(("Download & Extract Xibo Archive", "SUCCESS", f"v{XIBO_VERSION}"))
            except Exception as e:
                reports.append(("Download & Extract Xibo Archive", "FAILED", str(e)))
                raise e
        else:
            reports.append(("Download & Extract Xibo Archive", "SKIPPED", "Template files already exist"))

        # 3. Patch Docker Compose files for ARM64 if needed
        machine = platform.machine().lower()
        is_arm = "arm" in machine or "aarch64" in machine
        if is_arm:
            try:
                log_step("ARM64 Architecture Detected - Patching Docker Compose files")
                if platform.system() == "Linux":
                    log_info("Configuring QEMU emulation on Linux host...")
                    run_command(["apt-get", "update", "-y"])
                    try:
                        run_command(["apt-get", "install", "-y", "qemu-user-static", "binfmt-support"])
                    except subprocess.CalledProcessError:
                        run_command(["apt-get", "install", "-y", "qemu-user-binfmt", "binfmt-support"])
                    run_command(["docker", "run", "--privileged", "--rm", "tonistiigi/binfmt", "--install", "all"])
                patch_compose_files(install_dir)
                reports.append(("Patch Docker Compose (ARM64)", "SUCCESS", "Emulation and platform tags injected"))
            except Exception as e:
                reports.append(("Patch Docker Compose (ARM64)", "FAILED", str(e)))
                raise e
        else:
            reports.append(("Patch Docker Compose (ARM64)", "SKIPPED", "Not running on an ARM processor"))

        # 4. Handle permissions (Ubuntu specific)
        sudo_user = os.environ.get("SUDO_USER")
        if platform.system() == "Linux" and sudo_user:
            try:
                log_info(f"Adjusting folder ownership for user: {sudo_user}")
                run_command(["chown", "-R", f"{sudo_user}:{sudo_user}", install_dir])
                reports.append(("Configure Directory Permissions", "SUCCESS", f"Owner set to {sudo_user}"))
            except Exception as e:
                reports.append(("Configure Directory Permissions", "FAILED", str(e)))
                raise e
        else:
            reports.append(("Configure Directory Permissions", "SKIPPED", "Not on Ubuntu or running as normal user"))

        # 5. Configure environment and passwords
        config_env_path = os.path.join(install_dir, "config.env")
        config_template_path = os.path.join(install_dir, "config.env.template")
        
        # Wipe config.env if it exists but is blank/empty database password
        if os.path.exists(config_env_path):
            with open(config_env_path, "r") as f:
                content = f.read()
            if "MYSQL_PASSWORD=" in content and ("MYSQL_PASSWORD=\n" in content or content.endswith("MYSQL_PASSWORD=")):
                log_warn("Detected config.env with empty MYSQL_PASSWORD. Regenerating config...")
                os.remove(config_env_path)

        if not os.path.exists(config_env_path):
            try:
                shutil.copyfile(config_template_path, config_env_path)
                
                # Generate random password (alphanumeric, 16 chars)
                alphabet = string.ascii_letters + string.digits
                db_password = ''.join(secrets.choice(alphabet) for _ in range(16))
                
                with open(config_env_path, "r") as f:
                    lines = f.readlines()
                    
                new_lines = []
                for line in lines:
                    if line.startswith("MYSQL_PASSWORD="):
                        new_lines.append(f"MYSQL_PASSWORD={db_password}\n")
                    else:
                        new_lines.append(line)
                        
                with open(config_env_path, "w") as f:
                    f.writelines(new_lines)
                    
                reports.append(("Generate config.env & DB Passwords", "SUCCESS", "MySQL credentials generated"))
            except Exception as e:
                reports.append(("Generate config.env & DB Passwords", "FAILED", str(e)))
                raise e
        else:
            reports.append(("Generate config.env & DB Passwords", "SKIPPED", "config.env already exists"))

        # 6. Run docker-compose up
        try:
            log_step("Starting Xibo CMS Docker stack...")
            try:
                run_command(["docker", "compose", "down", "-v", "--remove-orphans"])
            except Exception:
                pass
            run_command(["docker", "compose", "up", "-d"])
            reports.append(("Start Xibo Containers", "SUCCESS", "All services active"))
        except Exception as e:
            reports.append(("Start Xibo Containers", "FAILED", str(e)))
            raise e

        # Print final successful report
        print_installation_report(reports)

    except Exception as e:
        # Print report showing failures
        print_installation_report(reports)
        raise e

def patch_compose_files(directory):
    """Parses and injects platform tag into Docker Compose templates."""
    patched_count = 0
    for filename in os.listdir(directory):
        if filename.endswith(".yml") or filename.endswith(".yml.template"):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                with open(filepath, "r") as f:
                    content = f.read()
                
                lines = content.splitlines()
                new_lines = []
                for line in lines:
                    new_lines.append(line)
                    # If line has image directive, inject platform under it with same indentation
                    if "image:" in line and not line.strip().startswith("#"):
                        indent = len(line) - len(line.lstrip())
                        new_lines.append(" " * indent + "platform: linux/amd64")
                
                with open(filepath, "w") as f:
                    f.write("\n".join(new_lines) + "\n")
                log_info(f"Patched Compose file: {filename}")
                patched_count += 1
    log_info(f"Successfully patched {patched_count} Docker Compose configuration templates for ARM64.")

def uninstall_xibo():
    """Stops containers, deletes volumes, deletes installation directory and symlinks."""
    install_dir = get_install_dir()
    log_warn(f"WARNING: This will completely delete Xibo CMS from {install_dir} including all database data!")
    confirm = input("Are you sure you want to uninstall and wipe all Xibo CMS data? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        log_info("Uninstall cancelled.")
        return

    log_step("Tearing down Docker container stack...")
    os.chdir(install_dir)
    try:
        run_command(["docker", "compose", "down", "-v", "--remove-orphans"])
    except Exception as e:
        log_warn(f"Warning during compose down: {e}")

    # Remove global symlink if exists
    symlink_path = "/usr/local/bin/xibo"
    if os.path.exists(symlink_path):
        log_info(f"Removing global symlink: {symlink_path}")
        try:
            os.remove(symlink_path)
        except Exception as e:
            log_warn(f"Failed to remove symlink (might need root/sudo): {e}")

    # Clean files
    if platform.system() == "Linux" and install_dir == "/opt/xibo":
        log_info(f"Removing installation directory: {install_dir}")
        try:
            # Since we might be running from /opt/xibo, we delete everything.
            # Python standard library loads files in memory so it will finish execution cleanly.
            shutil.rmtree(install_dir)
        except Exception as e:
            log_warn(f"Failed to delete directory {install_dir}: {e}. You can delete it manually.")
    else:
        # On macOS or custom directory, delete only the generated/downloaded assets to keep the tool repo intact
        log_info("Removing Xibo CMS configuration, downloaded templates, and database data...")
        generated_items = [
            "config.env",
            "xibo-install.log",
            "shared",
            "docker-compose.yml",
            "cms_custom-ports.yml.template",
            "cms_remote-mysql.yml",
            "config.env.template",
            "config.env.template-remote-mysql",
            "LICENSE"
        ]
        for item in generated_items:
            path = os.path.join(install_dir, item)
            if os.path.exists(path):
                try:
                    if os.path.isdir(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
                except Exception as e:
                    log_warn(f"Failed to delete {path}: {e}")
                    
    log_info("Xibo CMS has been successfully uninstalled.")

def upgrade_xibo(version=None):
    """Upgrades Xibo CMS to a new version by backing up DB, downloading new release, patching, and restarting."""
    if not version:
        version = input(f"Enter target Xibo CMS version to upgrade to (default: {XIBO_VERSION}): ").strip()
        if not version:
            version = XIBO_VERSION

    install_dir = get_install_dir()
    os.chdir(install_dir)

    # 1. Back up database first
    log_step("Backing up database before upgrading...")
    from src.db import backup_db
    try:
        backup_db()
    except Exception as e:
        log_error(f"Database backup failed: {e}")
        confirm = input("Do you want to proceed with upgrade without backup? (y/N): ").strip().lower()
        if confirm not in ['y', 'yes']:
            log_info("Upgrade aborted.")
            return

    # 2. Stop containers
    log_step("Stopping containers...")
    try:
        run_command(["docker", "compose", "down"])
    except Exception as e:
        log_warn(f"Warning during compose down: {e}")

    # 3. Download and extract new version
    log_step(f"Downloading and extracting Xibo CMS v{version}...")
    tarball_path = os.path.join(install_dir, "xibo-docker.tar.gz")
    archive_url = f"https://github.com/xibosignage/xibo-cms/releases/download/{version}/xibo-docker.tar.gz"
    
    try:
        run_command(["curl", "-L", "-o", tarball_path, archive_url])
        # Extract over existing files
        run_command(["tar", "-zxf", tarball_path, "--strip-components=1"])
        if os.path.exists(tarball_path):
            os.remove(tarball_path)
    except Exception as e:
        log_error(f"Failed to download/extract version {version}: {e}")
        log_info("Attempting to restart existing stack...")
        run_command(["docker", "compose", "up", "-d"])
        return

    # 4. Patch for ARM64 if needed
    machine = platform.machine().lower()
    is_arm = "arm" in machine or "aarch64" in machine
    if is_arm:
        log_step("ARM64 Architecture Detected - Patching Docker Compose files")
        patch_compose_files(install_dir)

    # 5. Restart containers
    log_step("Starting upgraded Xibo CMS Docker stack...")
    run_command(["docker", "compose", "up", "-d"])
    log_info(f"Xibo CMS successfully upgraded to v{version}.")

