import os
import sys
import subprocess
import datetime
from src.utils import log_info, log_error, get_install_dir, Colors

def parse_config_env():
    """Parses config.env and returns its variables as a dictionary."""
    install_dir = get_install_dir()
    config_path = os.path.join(install_dir, "config.env")
    if not os.path.exists(config_path):
        raise RuntimeError("config.env not found. Please install Xibo CMS first.")
    
    config = {}
    with open(config_path, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip()
    return config

def get_db_credentials():
    """Extracts database credentials from the config.env file."""
    config = parse_config_env()
    # Default values based on Xibo compose configuration
    db_user = config.get("MYSQL_USER", "cms")
    db_pass = config.get("MYSQL_PASSWORD")
    db_name = config.get("MYSQL_DATABASE", "cms")
    db_host = "127.0.0.1"
    # By default Xibo maps MySQL to localhost 3306 or standard compose settings
    db_port = "3306"
    
    if not db_pass:
        raise ValueError("MYSQL_PASSWORD is not set in config.env.")
        
    return db_host, db_port, db_user, db_pass, db_name

def open_db_shell():
    """Opens an interactive MySQL shell inside the db container."""
    install_dir = get_install_dir()
    os.chdir(install_dir)
    
    try:
        _, _, user, password, db_name = get_db_credentials()
    except Exception as e:
        log_error(str(e))
        return
        
    log_info("Opening database interactive shell... (Type 'exit' to quit)")
    
    # We must use subprocess.run directly with TTY for interactive shell.
    # docker compose exec -it cms-db mysql -u {user} -p{password} {db_name}
    cmd = [
        "docker", "compose", "exec", "-it", "cms-db",
        "mysql", f"-u{user}", f"-p{password}", db_name
    ]
    
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nExiting shell.")

def show_db_info():
    """Displays connection details and instructions for external database tools."""
    try:
        host, port, user, password, db_name = get_db_credentials()
    except Exception as e:
        log_error(str(e))
        return

    print(f"\n{Colors.BOLD}===================================================={Colors.NC}")
    print(f"{Colors.BOLD}            Database Connection Guide{Colors.NC}")
    print(f"{Colors.BOLD}===================================================={Colors.NC}")
    print(f"  Database Host:     {Colors.CYAN}{host}{Colors.NC} (from local host machine)")
    print(f"  Database Port:     {Colors.CYAN}{port}{Colors.NC}")
    print(f"  Database Name:     {Colors.CYAN}{db_name}{Colors.NC}")
    print(f"  Database Username: {Colors.CYAN}{user}{Colors.NC}")
    print(f"  Database Password: {Colors.YELLOW}{password}{Colors.NC}")
    print(f"----------------------------------------------------")
    print(f"How to Connect via CLI (from host):")
    print(f"  mysql -h {host} -P {port} -u {user} -p'{password}' {db_name}")
    print(f"\nHow to Connect via CLI (via Docker CLI wrapper):")
    print(f"  ./xibo db shell")
    print(f"\nHow to Connect via GUI Tool (DBeaver / TablePlus):")
    print(f"  1. Set Connection Type to MySQL / MariaDB.")
    print(f"  2. Server Host: 127.0.0.1  |  Port: 3306")
    print(f"  3. Database: {db_name}  |  Username: {user}")
    print(f"  4. Password: {password}")
    print(f"  Note: Ensure the 'db' container is active.")
    print(f"{Colors.BOLD}===================================================={Colors.NC}\n")

def backup_db(backup_file=None):
    """Creates a SQL dump backup of the database on the host machine."""
    install_dir = get_install_dir()
    os.chdir(install_dir)
    
    try:
        _, _, user, password, db_name = get_db_credentials()
    except Exception as e:
        log_error(str(e))
        return

    if not backup_file:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(install_dir, f"xibo_db_backup_{timestamp}.sql")
    else:
        backup_file = os.path.abspath(backup_file)

    log_info(f"Creating database backup... saving to {backup_file}")
    
    # We must use -T (no pseudo-TTY) to redirect output cleanly.
    # docker compose exec -T cms-db mysqldump --no-tablespaces -u{user} -p{password} {db_name} > {backup_file}
    cmd = f"docker compose exec -T cms-db mysqldump --no-tablespaces -u{user} -p'{password}' {db_name} > '{backup_file}'"
    
    try:
        subprocess.run(cmd, shell=True, check=True)
        log_info(f"Backup created successfully: {backup_file}")
    except subprocess.CalledProcessError as e:
        log_error(f"Failed to create backup: {e}")

def restore_db(backup_file):
    """Restores a database SQL dump backup into the container db."""
    install_dir = get_install_dir()
    os.chdir(install_dir)
    
    if not os.path.exists(backup_file):
        log_error(f"Backup file not found: {backup_file}")
        return

    try:
        _, _, user, password, db_name = get_db_credentials()
    except Exception as e:
        log_error(str(e))
        return

    log_warn(f"WARNING: Restoring database from {backup_file} will overwrite the current database!")
    confirm = input("Are you sure you want to continue? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        log_info("Database restore cancelled.")
        return

    log_info(f"Restoring database from {backup_file}...")
    
    # We must use -T (no pseudo-TTY) to feed inputs.
    # docker compose exec -T cms-db mysql -u{user} -p{password} {db_name} < {backup_file}
    cmd = f"docker compose exec -T cms-db mysql -u{user} -p'{password}' {db_name} < '{backup_file}'"
    
    try:
        subprocess.run(cmd, shell=True, check=True)
        log_info("Database restored successfully.")
    except subprocess.CalledProcessError as e:
        log_error(f"Failed to restore database: {e}")
