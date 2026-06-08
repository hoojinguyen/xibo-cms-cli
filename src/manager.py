import os
import sys
import subprocess
from src.utils import log_info, log_error, get_install_dir, run_command, Colors

def check_env_ready():
    """Verifies that the installation directory exists and contains a config.env."""
    install_dir = get_install_dir()
    if not os.path.exists(install_dir) or not os.path.exists(os.path.join(install_dir, "config.env")):
        raise RuntimeError(f"Xibo CMS is not installed in {install_dir}. Please run 'install' first.")
    return install_dir

def start_services():
    """Starts the Docker Compose container stack."""
    install_dir = check_env_ready()
    log_info("Starting Xibo CMS services...")
    os.chdir(install_dir)
    run_command(["docker", "compose", "up", "-d"])
    log_info("Services started successfully.")

def stop_services():
    """Stops the Docker Compose container stack."""
    install_dir = check_env_ready()
    log_info("Stopping Xibo CMS services...")
    os.chdir(install_dir)
    run_command(["docker", "compose", "down"])
    log_info("Services stopped successfully.")

def restart_services():
    """Restarts the Docker Compose container stack."""
    install_dir = check_env_ready()
    log_info("Restarting Xibo CMS services...")
    os.chdir(install_dir)
    run_command(["docker", "compose", "restart"])
    log_info("Services restarted successfully.")

def show_status():
    """Queries and displays the container status."""
    install_dir = check_env_ready()
    os.chdir(install_dir)
    
    log_info("Checking container status...")
    stdout, _ = run_command(["docker", "compose", "ps"], capture_output=True)
    
    # Check overall health based on container status
    running_count = sum(1 for line in stdout.splitlines() if "running" in line.lower() or "up" in line.lower())
    total_containers = len(stdout.splitlines()) - 1  # Subtract header line
    
    # Custom colored dashboard header
    print(f"\n{Colors.BOLD}===================================================={Colors.NC}")
    print(f"{Colors.BOLD}            Xibo CMS Service Dashboard{Colors.NC}")
    print(f"{Colors.BOLD}===================================================={Colors.NC}")
    
    if running_count > 0:
        status_text = f"{Colors.GREEN}ACTIVE ({running_count} services running){Colors.NC}"
    else:
        status_text = f"{Colors.RED}STOPPED{Colors.NC}"
        
    print(f"Overall Status: {status_text}")
    print(f"Install Dir:    {install_dir}")
    print(f"----------------------------------------------------")
    print(stdout)
    print(f"{Colors.BOLD}===================================================={Colors.NC}\n")

def stream_logs(service=None, follow=False):
    """Streams container logs directly to stdout/stderr."""
    install_dir = check_env_ready()
    os.chdir(install_dir)
    
    cmd = ["docker", "compose", "logs"]
    if follow:
        cmd.append("-f")
    if service:
        cmd.append(service)
        
    log_info(f"Streaming logs for {service if service else 'all services'}... (Press Ctrl+C to exit)")
    
    try:
        # Run subprocess directly connecting stdout/stderr to the console, so it remains interactive and Ctrl+C works.
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\nLog streaming stopped.")
    except subprocess.CalledProcessError as e:
        log_error(f"Error displaying logs: {e}")
