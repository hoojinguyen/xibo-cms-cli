#!/usr/bin/env bash
# Setup & Prerequisite Bootstrap Script for Xibo CMS CLI Controller
# Supports Ubuntu and macOS

set -euo pipefail

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}================================================================${NC}"
echo -e "${GREEN}      Xibo CMS Installer & CLI Bootstrapper                      ${NC}"
echo -e "${GREEN}================================================================${NC}"

# Detect OS
OS_TYPE="$(uname -s)"

# 1. OS-Specific Permissions and Dependencies Setup
if [ "$OS_TYPE" = "Linux" ]; then
    # Ubuntu verification
    if [ ! -f /etc/debian_version ]; then
        echo -e "${RED}Error: Linux support is currently optimized for Ubuntu/Debian distributions.${NC}"
        exit 1
    fi

    # Check root privileges
    if [ "$EUID" -ne 0 ]; then
        echo -e "${RED}Error: On Linux/Ubuntu, this script must be run as root or via sudo.${NC}"
        echo -e "Usage: sudo ./install.sh"
        exit 1
    fi

    echo -e "\n${YELLOW}[1/4] Updating Ubuntu package repositories...${NC}"
    apt-get update -y
    apt-get install -y ca-certificates curl gnupg lsb-release wget python3

    # Check if Docker is installed, otherwise install it
    if ! command -v docker &> /dev/null; then
        echo -e "\n${YELLOW}[2/4] Docker not detected. Configuring official Docker repository...${NC}"
        mkdir -p /etc/apt/keyrings
        if [ -f /etc/apt/keyrings/docker.gpg ]; then
            rm -f /etc/apt/keyrings/docker.gpg
        fi
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg

        echo \
          "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
          $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

        echo -e "\n${YELLOW}[3/4] Installing Docker Engine & Compose plugin...${NC}"
        apt-get update -y
        apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

        # Enable Docker
        systemctl enable --now docker
        systemctl enable --now containerd

        # Add sudo user to docker group if applicable
        SUDO_USER_NAME=${SUDO_USER:-}
        if [ -n "$SUDO_USER_NAME" ]; then
            usermod -aG docker "$SUDO_USER_NAME"
            echo -e "${GREEN}Added user '$SUDO_USER_NAME' to the 'docker' group.${NC}"
        fi
    else
        echo -e "\n${GREEN}[2/4] Docker is already installed.${NC}"
        echo -e "${GREEN}[3/4] Skipping Docker installation.${NC}"
    fi

elif [ "$OS_TYPE" = "Darwin" ]; then
    echo -e "\n${YELLOW}[1/4] Checking macOS development tools...${NC}"
    
    # Check Python 3
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Python 3 is not installed.${NC}"
        echo -e "Installing Xcode Command Line Tools to acquire Python 3..."
        xcode-select --install || true
        echo -e "Please complete the Xcode tools installer window and run this script again."
        exit 1
    fi
    echo -e "${GREEN}Python 3 is installed: $(python3 --version)${NC}"

    # Check Docker Desktop / Docker Command
    if ! command -v docker &> /dev/null; then
        echo -e "\n${YELLOW}[2/4] Docker CLI not found. Checking Homebrew...${NC}"
        if ! command -v brew &> /dev/null; then
            echo -e "${RED}Error: Homebrew is required to auto-install Docker on macOS.${NC}"
            echo -e "Please install Homebrew (https://brew.sh/) or install Docker Desktop manually."
            exit 1
        fi
        
        echo -e "Installing Docker CLI and Docker Desktop via Homebrew Cask..."
        brew install --cask docker
    else
        echo -e "${GREEN}Docker CLI is already installed.${NC}"
    fi
    
    # Guide macOS user to open Docker Desktop if not running
    if ! docker info &> /dev/null; then
        echo -e "\n${YELLOW}[3/4] Starting Docker Desktop application...${NC}"
        open -a Docker || true
        echo -e "${YELLOW}Please wait for Docker Desktop to finish launching, then press Enter to continue...${NC}"
        read -r
    else
        echo -e "\n${GREEN}[3/4] Docker daemon is running.${NC}"
    fi

else
    echo -e "${RED}Unsupported Operating System: $OS_TYPE${NC}"
    exit 1
fi

# Ensure executable permissions on python files and root wrapper
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "${SCRIPT_DIR}/xibo"

echo -e "\n${YELLOW}[4/4] Invoking Xibo CLI Python Installer...${NC}"
"${SCRIPT_DIR}/xibo" install

# Create global binary symlink
if [ -d /usr/local/bin ] && [ ! -f /usr/local/bin/xibo ]; then
    if [ "$OS_TYPE" = "Linux" ]; then
        ln -sf "/opt/xibo/xibo" /usr/local/bin/xibo
        echo -e "\n${GREEN}Created global command symlink: /usr/local/bin/xibo${NC}"
        echo -e "You can now run 'xibo' from anywhere on the server."
    elif [ "$OS_TYPE" = "Darwin" ]; then
        if ln -sf "${SCRIPT_DIR}/xibo" /usr/local/bin/xibo 2>/dev/null; then
            echo -e "\n${GREEN}Created global command symlink: /usr/local/bin/xibo${NC}"
            echo -e "You can now run 'xibo' from anywhere on your Mac."
        else
            echo -e "\n${YELLOW}To run 'xibo' from anywhere on your Mac, create a symlink manually:${NC}"
            echo -e "  sudo ln -sf \"${SCRIPT_DIR}/xibo\" /usr/local/bin/xibo"
        fi
    fi
fi

echo -e "\n${GREEN}================================================================${NC}"
echo -e "${GREEN}      Bootstrap Setup Succeeded!                                 ${NC}"
echo -e "================================================================"
if [ "$OS_TYPE" = "Darwin" ]; then
    echo -e "Run the control panel using: ${YELLOW}./xibo${NC}"
else
    echo -e "Run the control panel using: ${YELLOW}xibo${NC} or ${YELLOW}/opt/xibo/xibo${NC}"
fi
echo -e "================================================================\n"
