import os
import sys
import argparse
from src.utils import setup_logging, log_error, get_install_dir, Colors
from src.installer import run_installation, uninstall_xibo, upgrade_xibo
from src.manager import start_services, stop_services, restart_services, show_status, stream_logs
from src.db import open_db_shell, show_db_info, backup_db, restore_db

def run_interactive_menu():
    """Starts the interactive terminal user interface."""
    setup_logging()
    
    while True:
        # Clear screen for a premium, clean look
        os.system('clear' if os.name != 'nt' else 'cls')
        
        # Determine status briefly to display in dashboard
        install_dir = get_install_dir()
        config_exists = os.path.exists(os.path.join(install_dir, "config.env"))
        
        # Display Dashboard Header
        print(f"{Colors.BOLD}{Colors.CYAN}===================================================={Colors.NC}")
        print(f"{Colors.BOLD}{Colors.CYAN}            Xibo CMS Control Center{Colors.NC}")
        print(f"{Colors.BOLD}{Colors.CYAN}===================================================={Colors.NC}")
        
        if config_exists:
            # Check if docker containers are running by running docker compose ps --format json or similar, 
            # but a quick system check is enough
            try:
                import subprocess
                res = subprocess.run(["docker", "compose", "ps", "--format", "json"], cwd=install_dir, capture_output=True, text=True)
                if "running" in res.stdout:
                    status_str = f"{Colors.GREEN}RUNNING (Active){Colors.NC}"
                else:
                    status_str = f"{Colors.YELLOW}STOPPED (Inactive){Colors.NC}"
            except Exception:
                status_str = f"{Colors.RED}UNKNOWN (Docker error){Colors.NC}"
        else:
            status_str = f"{Colors.RED}NOT INSTALLED{Colors.NC}"
            
        print(f"  Current Status: {status_str}")
        print(f"  Install Directory: {Colors.BLUE}{install_dir}{Colors.NC}")
        print(f"{Colors.BOLD}{Colors.CYAN}===================================================={Colors.NC}")
        print("  1)  Install / Reinstall Xibo CMS")
        print("  2)  Start Xibo CMS Services")
        print("  3)  Stop Xibo CMS Services")
        print("  4)  Restart Xibo CMS Services")
        print("  5)  View Container Status")
        print("  6)  Stream Live Logs")
        print("  7)  Open Database Terminal Shell")
        print("  8)  View Database Connection Guide")
        print("  9)  Backup Database (SQL Dump)")
        print("  10) Restore Database (SQL Dump)")
        print("  11) Upgrade Xibo CMS Version")
        print("  12) Uninstall Xibo CMS Stack")
        print("  13) Exit Control Center")
        print(f"{Colors.BOLD}{Colors.CYAN}===================================================={Colors.NC}")
        
        try:
            choice = input(f"{Colors.BOLD}Enter choice [1-13]: {Colors.NC}").strip()
            
            if choice == "1":
                run_installation()
            elif choice == "2":
                start_services()
            elif choice == "3":
                stop_services()
            elif choice == "4":
                restart_services()
            elif choice == "5":
                show_status()
            elif choice == "6":
                # Tail all container logs
                stream_logs(follow=True)
            elif choice == "7":
                open_db_shell()
            elif choice == "8":
                show_db_info()
            elif choice == "9":
                backup_db()
            elif choice == "10":
                backup_path = input("Enter path to SQL backup file: ").strip()
                if backup_path:
                    restore_db(backup_path)
                else:
                    print("No backup file provided.")
            elif choice == "11":
                upgrade_xibo()
            elif choice == "12":
                uninstall_xibo()
            elif choice == "13" or choice.lower() in ["exit", "q", "quit"]:
                print(f"\n{Colors.GREEN}Goodbye!{Colors.NC}\n")
                break
            else:
                print(f"\n{Colors.RED}Invalid option, please choose between 1 and 13.{Colors.NC}")
                
            input(f"\n{Colors.YELLOW}Press Enter to return to menu...{Colors.NC}")
            
        except KeyboardInterrupt:
            print(f"\n\n{Colors.GREEN}Goodbye!{Colors.NC}\n")
            break
        except Exception as e:
            log_error(f"Error executing command: {e}")
            input(f"\n{Colors.YELLOW}Press Enter to return to menu...{Colors.NC}")

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Xibo CMS Multi-Platform Command Line Interface (CLI) Controller.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Management Subcommands")
    
    # install
    subparsers.add_parser("install", help="Install Xibo CMS and setup environment.")
    
    # start
    subparsers.add_parser("start", help="Start the Xibo CMS containers.")
    
    # stop
    subparsers.add_parser("stop", help="Stop the Xibo CMS containers.")
    
    # restart
    subparsers.add_parser("restart", help="Restart the Xibo CMS containers.")
    
    # status
    subparsers.add_parser("status", help="Inspect status of active services.")
    
    # logs
    log_parser = subparsers.add_parser("logs", help="View container logs.")
    log_parser.add_argument("service", nargs="?", default=None, help="Optional specific service to logs (e.g. web, db, cms)")
    log_parser.add_argument("-f", "--follow", action="store_true", help="Follow logs output in real-time.")
    
    # db subparser
    db_parser = subparsers.add_parser("db", help="Database utility tasks.")
    db_sub = db_parser.add_subparsers(dest="db_command", help="Database Commands")
    
    db_sub.add_parser("shell", help="Drop into MySQL CLI shell in container.")
    db_sub.add_parser("info", help="Print credentials and connection guides.")
    
    bk_parser = db_sub.add_parser("backup", help="Create database SQL dump.")
    bk_parser.add_argument("-f", "--file", default=None, help="Output backup file path.")
    
    rst_parser = db_sub.add_parser("restore", help="Restore database from SQL dump.")
    rst_parser.add_argument("file", help="Path to SQL dump file.")
    
    # upgrade
    up_parser = subparsers.add_parser("upgrade", help="Upgrade Xibo CMS to a new version.")
    up_parser.add_argument("version", nargs="?", default=None, help="Optional version number (e.g. 4.4.3)")
    
    # uninstall
    subparsers.add_parser("uninstall", help="Uninstall Xibo CMS, teardown containers and delete data.")

    # Parse arguments
    args = parser.parse_args()
    
    # If no subcommand is passed, start the Interactive TUI
    if args.command is None:
        run_interactive_menu()
        return

    # Direct CLI command execution
    setup_logging()
    
    try:
        if args.command == "install":
            run_installation()
        elif args.command == "upgrade":
            upgrade_xibo(version=args.version)
        elif args.command == "uninstall":
            uninstall_xibo()
        elif args.command == "start":
            start_services()
        elif args.command == "stop":
            stop_services()
        elif args.command == "restart":
            restart_services()
        elif args.command == "status":
            show_status()
        elif args.command == "logs":
            stream_logs(service=args.service, follow=args.follow)
        elif args.command == "db":
            if args.db_command == "shell":
                open_db_shell()
            elif args.db_command == "info":
                show_db_info()
            elif args.db_command == "backup":
                backup_db(backup_file=args.file)
            elif args.db_command == "restore":
                restore_db(backup_file=args.file)
            else:
                db_parser.print_help()
        else:
            parser.print_help()
            
    except Exception as e:
        log_error(str(e))
        sys.exit(1)

if __name__ == "__main__":
    main()
