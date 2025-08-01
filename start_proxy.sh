#!/bin/bash

# ZenZeFi Mercedes Proxy Startup Script
# Usage: ./start_proxy.sh [options]

# Default configuration
LISTEN_PORT=8080
TARGET_HOST="192.168.1.1"
TARGET_PORT=502
LOG_LEVEL="INFO"
CONFIG_FILE="config.json"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "ZenZeFi Mercedes Proxy Startup Script"
    echo "Usage: $0 [options]"
    echo ""
    echo "Options:"
    echo "  -p, --port PORT         Listen port (default: $LISTEN_PORT)"
    echo "  -h, --host HOST         Target ECU host (default: $TARGET_HOST)"
    echo "  -t, --target-port PORT  Target ECU port (default: $TARGET_PORT)"
    echo "  -l, --log-level LEVEL   Log level: DEBUG, INFO, WARNING, ERROR (default: $LOG_LEVEL)"
    echo "  -c, --config FILE       Configuration file (default: $CONFIG_FILE)"
    echo "  -d, --daemon            Run as daemon"
    echo "  -k, --kill              Kill running proxy"
    echo "  -s, --status            Show proxy status"
    echo "  --help                  Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                      # Start with default settings"
    echo "  $0 -p 8081 -h 192.168.1.100 -l DEBUG"
    echo "  $0 --daemon             # Run in background"
    echo "  $0 --kill               # Stop running proxy"
}

# Function to check if proxy is running
check_proxy_status() {
    local pid_file="zenzefi_proxy.pid"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            print_info "Proxy is running with PID: $pid"
            return 0
        else
            print_warning "PID file exists but process not running. Cleaning up..."
            rm -f "$pid_file"
            return 1
        fi
    else
        print_info "Proxy is not running"
        return 1
    fi
}

# Function to kill running proxy
kill_proxy() {
    local pid_file="zenzefi_proxy.pid"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            print_info "Stopping proxy (PID: $pid)..."
            kill "$pid"
            sleep 2
            
            if ps -p "$pid" > /dev/null 2>&1; then
                print_warning "Process still running, force killing..."
                kill -9 "$pid"
                sleep 1
            fi
            
            rm -f "$pid_file"
            print_success "Proxy stopped successfully"
        else
            print_warning "PID file exists but process not running"
            rm -f "$pid_file"
        fi
    else
        print_error "Proxy is not running"
    fi
}

# Function to start proxy
start_proxy() {
    local daemon_mode=$1
    
    # Check if already running
    if check_proxy_status > /dev/null 2>&1; then
        print_error "Proxy is already running"
        exit 1
    fi
    
    # Check if Python script exists
    if [ ! -f "zenzefi_mercedes_proxy.py" ]; then
        print_error "zenzefi_mercedes_proxy.py not found"
        exit 1
    fi
    
    print_info "Starting ZenZeFi Mercedes Proxy..."
    print_info "Listen Port: $LISTEN_PORT"
    print_info "Target ECU: $TARGET_HOST:$TARGET_PORT"
    print_info "Log Level: $LOG_LEVEL"
    
    # Build command
    local cmd="python3 zenzefi_mercedes_proxy.py"
    cmd="$cmd --listen-port $LISTEN_PORT"
    cmd="$cmd --target-host $TARGET_HOST"
    cmd="$cmd --target-port $TARGET_PORT"
    cmd="$cmd --log-level $LOG_LEVEL"
    
    if [ "$daemon_mode" = true ]; then
        print_info "Starting in daemon mode..."
        nohup $cmd > zenzefi_proxy.out 2>&1 &
        local pid=$!
        echo $pid > zenzefi_proxy.pid
        print_success "Proxy started in background with PID: $pid"
        print_info "Output logged to: zenzefi_proxy.out"
        print_info "Proxy logs: zenzefi_mercedes_proxy.log"
    else
        print_info "Starting in foreground mode..."
        print_info "Press Ctrl+C to stop the proxy"
        exec $cmd
    fi
}

# Parse command line arguments
DAEMON_MODE=false
KILL_MODE=false
STATUS_MODE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--port)
            LISTEN_PORT="$2"
            shift 2
            ;;
        -h|--host)
            TARGET_HOST="$2"
            shift 2
            ;;
        -t|--target-port)
            TARGET_PORT="$2"
            shift 2
            ;;
        -l|--log-level)
            LOG_LEVEL="$2"
            shift 2
            ;;
        -c|--config)
            CONFIG_FILE="$2"
            shift 2
            ;;
        -d|--daemon)
            DAEMON_MODE=true
            shift
            ;;
        -k|--kill)
            KILL_MODE=true
            shift
            ;;
        -s|--status)
            STATUS_MODE=true
            shift
            ;;
        --help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Execute based on mode
if [ "$KILL_MODE" = true ]; then
    kill_proxy
elif [ "$STATUS_MODE" = true ]; then
    check_proxy_status
else
    start_proxy "$DAEMON_MODE"
fi