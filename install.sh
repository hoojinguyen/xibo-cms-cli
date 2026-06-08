#!/usr/bin/env bash
# Setup & Prerequisite Bootstrap Script for Xibo CMS CLI Controller
# Supports Ubuntu and macOS

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Initialize step statuses
OS_CHECK="PENDING"
PYTHON_CHECK="PENDING"
DOCKER_CHECK="PENDING"
DAEMON_CHECK="PENDING"
XIBO_INSTALL="PENDING"
SYMLINK_CHECK="PENDING"

print_bootstrap_summary() {
    echo -e "\n${GREEN}================================================================${NC}"
    echo -e "${GREEN}      Xibo CMS Bootstrap Setup Summary                          ${NC}"
    echo -e "================================================================"
    
    print_step_line() {
        local step_name="$1"
        local status="$2"
        local color=""
        if [ "$status" = "SUCCESS" ]; then
            color="${GREEN}"
        elif [ "$status" = "SKIPPED" ]; then
            color="${YELLOW}"
        elif [ "$status" = "FAILED" ]; then
            color="${RED}"
        else
            color="${NC}"
        fi
        printf "  [%b%-7s%b] %s\n" "${color}" "${status}" "${NC}" "${step_name}"
    }

    print_step_line "OS Compatibility Check" "$OS_CHECK"
    print_step_line "Verify Python 3 Presence" "$PYTHON_CHECK"
    print_step_line "Install/Verify Docker Engine" "$DOCKER_CHECK"
    print_step_line "Verify Docker Daemon Health" "$DAEMON_CHECK"
    print_step_line "Invoke Python CMS Installer" "$XIBO_INSTALL"
    print_step_line "Create Global CLI Symlink" "$SYMLINK_CHECK"
    
    echo -e "================================================================"
}

echo -e "${GREEN}================================================================${NC}"
echo -e "${GREEN}      Xibo CMS Installer & CLI Bootstrapper                      ${NC}"
echo -e "${GREEN}================================================================${NC}"

# 1. Detect and Check OS compatibility
OS_TYPE="$(uname -s)"
if [ "$OS_TYPE" = "Linux" ]; then
    if [ ! -f /etc/debian_version ]; then
        echo -e "${RED}Error: Linux support is optimized for Ubuntu/Debian.${NC}"
        OS_CHECK="FAILED"
        print_bootstrap_summary
        exit 1
    fi
    if [ "$EUID" -ne 0 ]; then
        echo -e "${RED}Error: On Linux/Ubuntu, this script must be run as root or via sudo.${NC}"
        echo -e "Usage: sudo ./install.sh"
        OS_CHECK="FAILED"
        print_bootstrap_summary
        exit 1
    fi
    OS_CHECK="SUCCESS"

    # Verify/Install Python 3
    echo -e "\n${YELLOW}[1/4] Checking Python 3...${NC}"
    apt-get update -y && apt-get install -y python3 curl gnupg lsb-release wget
    if command -v python3 &> /dev/null; then
        PYTHON_CHECK="SUCCESS"
    else
        PYTHON_CHECK="FAILED"
        print_bootstrap_summary
        exit 1
    fi

    # Verify/Install Docker
    if ! command -v docker &> /dev/null; then
        echo -e "\n${YELLOW}[2/4] Docker not detected. Installing Docker Engine...${NC}"
        mkdir -p /etc/apt/keyrings
        rm -f /etc/apt/keyrings/docker.gpg
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        
        echo \
          "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
          $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

        apt-get update -y
        if apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin; then
            systemctl enable --now docker
            systemctl enable --now containerd
            
            SUDO_USER_NAME=${SUDO_USER:-}
            if [ -n "$SUDO_USER_NAME" ]; then
                usermod -aG docker "$SUDO_USER_NAME"
            fi
            DOCKER_CHECK="SUCCESS"
        else
            DOCKER_CHECK="FAILED"
            print_bootstrap_summary
            exit 1
        fi
    else
        echo -e "\n${GREEN}[2/4] Docker is already installed.${NC}"
        DOCKER_CHECK="SKIPPED"
    fi

    # Verify Daemon Health
    if docker info &> /dev/null; then
        DAEMON_CHECK="SUCCESS"
    else
        DAEMON_CHECK="FAILED"
        print_bootstrap_summary
        exit 1
    fi

elif [ "$OS_TYPE" = "Darwin" ]; then
    OS_CHECK="SUCCESS"
    
    # Verify/Install Python 3
    echo -e "\n${YELLOW}[1/4] Checking Python 3...${NC}"
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Python 3 is not installed. Requesting Xcode tools...${NC}"
        xcode-select --install || true
        PYTHON_CHECK="FAILED"
        print_bootstrap_summary
        exit 1
    fi
    PYTHON_CHECK="SUCCESS"

    # Verify/Install Docker
    if ! command -v docker &> /dev/null; then
        echo -e "\n${YELLOW}[2/4] Docker CLI not found. Checking Homebrew...${NC}"
        if ! command -v brew &> /dev/null; then
            echo -e "${RED}Error: Homebrew is required to install Docker on macOS.${NC}"
            DOCKER_CHECK="FAILED"
            print_bootstrap_summary
            exit 1
        fi
        if brew install --cask docker; then
            DOCKER_CHECK="SUCCESS"
        else
            DOCKER_CHECK="FAILED"
            print_bootstrap_summary
            exit 1
        fi
    else
        DOCKER_CHECK="SKIPPED"
    fi

    # Verify Daemon Health
    if ! docker info &> /dev/null; then
        echo -e "\n${YELLOW}[3/4] Launching Docker Desktop...${NC}"
        open -a Docker || true
        echo -e "${YELLOW}Please wait for Docker Desktop to finish launching, then press Enter to continue...${NC}"
        read -r
        if docker info &> /dev/null; then
            DAEMON_CHECK="SUCCESS"
        else
            DAEMON_CHECK="FAILED"
            print_bootstrap_summary
            exit 1
        fi
    else
        DAEMON_CHECK="SUCCESS"
    fi

else
    echo -e "${RED}Unsupported OS: $OS_TYPE${NC}"
    OS_CHECK="FAILED"
    print_bootstrap_summary
    exit 1
fi

# Ensure executable wrapper
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "${SCRIPT_DIR}/xibo"

# Deploy CLI files to /opt/xibo on Linux so they are globally accessible
if [ "$OS_TYPE" = "Linux" ]; then
    echo -e "\n${YELLOW}Deploying CLI control files to /opt/xibo...${NC}"
    mkdir -p /opt/xibo
    cp -rf "${SCRIPT_DIR}/xibo" "${SCRIPT_DIR}/src" /opt/xibo/
    chmod +x /opt/xibo/xibo
    RUN_DIR="/opt/xibo"
else
    RUN_DIR="${SCRIPT_DIR}"
fi

# Invoke Python Installer
echo -e "\n${YELLOW}[4/4] Invoking Xibo CLI Python Installer...${NC}"
if "${RUN_DIR}/xibo" install; then
    XIBO_INSTALL="SUCCESS"
else
    XIBO_INSTALL="FAILED"
    print_bootstrap_summary
    exit 1
fi

# Create global symlink
SYMLINK_CHECK="SKIPPED"
if [ -d /usr/local/bin ] && [ ! -f /usr/local/bin/xibo ]; then
    if [ "$OS_TYPE" = "Linux" ]; then
        if ln -sf "/opt/xibo/xibo" /usr/local/bin/xibo; then
            SYMLINK_CHECK="SUCCESS"
        else
            SYMLINK_CHECK="FAILED"
        fi
    elif [ "$OS_TYPE" = "Darwin" ]; then
        if ln -sf "${SCRIPT_DIR}/xibo" /usr/local/bin/xibo 2>/dev/null; then
            SYMLINK_CHECK="SUCCESS"
        else
            # Not writeable by default user on macOS
            SYMLINK_CHECK="SKIPPED"
        fi
    fi
fi

# Print final bootstrap report
print_bootstrap_summary

if [ "$SYMLINK_CHECK" = "SKIPPED" ] && [ "$OS_TYPE" = "Darwin" ]; then
    echo -e "\n${YELLOW}Note: To execute 'xibo' from anywhere on your Mac, create the symlink manually:${NC}"
    echo -e "  sudo ln -sf \"${SCRIPT_DIR}/xibo\" /usr/local/bin/xibo"
fi

echo -e "\n${GREEN}Bootstrap Setup Completed Successfully!${NC}\n"
