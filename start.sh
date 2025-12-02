#!/bin/bash

# 🌩️ Cloudless Internet Platform Launcher
# Production-grade startup script for the decentralized internet platform

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
CLOUDLESS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_CMD="python3"
NODE_CMD="node"
NPM_CMD="npm"

# Default configuration
HOST="localhost"
PORT="8080"
DEMO_MODE="true"
VERBOSE="false"
FRONTEND_PORT="3000"

# Print banner
print_banner() {
    echo -e "${BLUE}"
    echo "🌩️ ========================================"
    echo "   CLOUDLESS INTERNET PLATFORM"
    echo "   Decentralized Network Infrastructure"
    echo "========================================${NC}"
    echo ""
}

# Print usage information
print_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -h, --host HOST           Host to bind to (default: localhost)"
    echo "  -p, --port PORT           Port to bind to (default: 8080)"
    echo "  --frontend-port PORT      Frontend port (default: 3000)"
    echo "  --demo                    Run in demo mode with sample data"
    echo "  --production              Run in production mode"
    echo "  --verbose                 Enable verbose logging"
    echo "  --stop                    Stop all running services"
    echo "  --status                  Check service status"
    echo "  --help                    Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --demo                    # Start with demo data"
    echo "  $0 --host 0.0.0.0 --demo    # Start accessible on network"
    echo "  $0 --production             # Production deployment"
    echo "  $0 --status                 # Check running services"
}

# Check dependencies
check_dependencies() {
    echo -e "${YELLOW}🔍 Checking dependencies...${NC}"
    
    # Check Python
    if ! command -v $PYTHON_CMD &> /dev/null; then
        echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version | cut -d' ' -f2)
    echo -e "${GREEN}✅ Python $PYTHON_VERSION found${NC}"
    
    # Check Node.js (optional for development)
    if command -v $NODE_CMD &> /dev/null; then
        NODE_VERSION=$($NODE_CMD --version)
        echo -e "${GREEN}✅ Node.js $NODE_VERSION found${NC}"
        HAS_NODE=true
    else
        echo -e "${YELLOW}⚠️  Node.js not found. Frontend will use built-in server${NC}"
        HAS_NODE=false
    fi
    
    # Check npm (optional)
    if command -v $NPM_CMD &> /dev/null; then
        NPM_VERSION=$($NPM_CMD --version)
        echo -e "${GREEN}✅ npm $NPM_VERSION found${NC}"
        HAS_NPM=true
    else
        HAS_NPM=false
    fi
    
    echo ""
}

# Install Python dependencies
install_python_deps() {
    echo -e "${YELLOW}📦 Installing Python dependencies...${NC}"
    
    if [ -f "$CLOUDLESS_DIR/requirements.txt" ]; then
        $PYTHON_CMD -m pip install -r "$CLOUDLESS_DIR/requirements.txt"
        echo -e "${GREEN}✅ Python dependencies installed${NC}"
    else
        echo -e "${YELLOW}⚠️  requirements.txt not found, installing core dependencies${NC}"
        $PYTHON_CMD -m pip install fastapi uvicorn websockets aiofiles cryptography numpy
    fi
}

# Install Node.js dependencies
install_node_deps() {
    if [ "$HAS_NODE" = true ] && [ "$HAS_NPM" = true ]; then
        echo -e "${YELLOW}📦 Installing Node.js dependencies...${NC}"
        
        if [ -f "$CLOUDLESS_DIR/package.json" ]; then
            cd "$CLOUDLESS_DIR"
            $NPM_CMD install
            echo -e "${GREEN}✅ Node.js dependencies installed${NC}"
            cd - > /dev/null
        fi
    fi
}

# Create necessary directories
create_directories() {
    echo -e "${YELLOW}📁 Creating directories...${NC}"
    
    mkdir -p "$CLOUDLESS_DIR/data"
    mkdir -p "$CLOUDLESS_DIR/logs"
    mkdir -p "$CLOUDLESS_DIR/storage"
    mkdir -p "$CLOUDLESS_DIR/tmp"
    
    echo -e "${GREEN}✅ Directories created${NC}"
}

# Generate configuration
generate_config() {
    echo -e "${YELLOW}⚙️  Generating configuration...${NC}"
    
    # Create environment file
    cat > "$CLOUDLESS_DIR/.env" << EOF
CLOUDLESS_HOST=$HOST
CLOUDLESS_PORT=$PORT
CLOUDLESS_FRONTEND_PORT=$FRONTEND_PORT
CLOUDLESS_DEMO=$DEMO_MODE
CLOUDLESS_VERBOSE=$VERBOSE
CLOUDLESS_ENCRYPTION_KEY=$(openssl rand -base64 32)
CLOUDLESS_STORAGE_KEY=$(openssl rand -base64 32)
EOF
    
    echo -e "${GREEN}✅ Configuration generated${NC}"
}

# Start frontend server
start_frontend() {
    echo -e "${YELLOW}🌐 Starting frontend server...${NC}"
    
    if [ "$HAS_NODE" = true ] && [ "$HAS_NPM" = true ] && [ -f "$CLOUDLESS_DIR/package.json" ]; then
        # Use npm start if available
        cd "$CLOUDLESS_DIR"
        $NPM_CMD start -- --port $FRONTEND_PORT &
        FRONTEND_PID=$!
        cd - > /dev/null
    else
        # Use Python's built-in server
        cd "$CLOUDLESS_DIR/frontend"
        $PYTHON_CMD -m http.server $FRONTEND_PORT &
        FRONTEND_PID=$!
        cd - > /dev/null
    fi
    
    echo -e "${GREEN}✅ Frontend server started on port $FRONTEND_PORT${NC}"
}

# Start backend services
start_backend() {
    echo -e "${YELLOW}🚀 Starting Cloudless Internet backend...${NC}"
    
    cd "$CLOUDLESS_DIR/backend"
    
    ARGS="--host $HOST --port $PORT"
    if [ "$DEMO_MODE" = "true" ]; then
        ARGS="$ARGS --demo"
    fi
    if [ "$VERBOSE" = "true" ]; then
        ARGS="$ARGS --verbose"
    fi
    
    $PYTHON_CMD main_server.py $ARGS &
    BACKEND_PID=$!
    
    cd - > /dev/null
    
    echo -e "${GREEN}✅ Backend services started on port $PORT${NC}"
}

# Wait for services to be ready
wait_for_services() {
    echo -e "${YELLOW}⏳ Waiting for services to be ready...${NC}"
    
    # Wait for backend
    for i in {1..30}; do
        if curl -s "http://$HOST:$PORT/api/status" > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Backend services are ready${NC}"
            break
        fi
        if [ $i -eq 30 ]; then
            echo -e "${RED}❌ Backend services failed to start${NC}"
            exit 1
        fi
        sleep 1
    done
    
    # Wait for frontend
    for i in {1..10}; do
        if curl -s "http://$HOST:$FRONTEND_PORT/" > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Frontend server is ready${NC}"
            break
        fi
        if [ $i -eq 10 ]; then
            echo -e "${YELLOW}⚠️  Frontend server may not be ready yet${NC}"
        fi
        sleep 1
    done
}

# Print service information
print_service_info() {
    echo ""
    echo -e "${GREEN}🎉 Cloudless Internet Platform is now running!${NC}"
    echo ""
    echo -e "${BLUE}📊 Service Information:${NC}"
    echo -e "  🌐 Web Interface: ${GREEN}http://$HOST:$FRONTEND_PORT${NC}"
    echo -e "  📡 Backend API:   ${GREEN}http://$HOST:$PORT${NC}"
    echo -e "  🔗 WebSocket:     ${GREEN}ws://$HOST:$PORT/ws${NC}"
    echo ""
    echo -e "${BLUE}🔧 Service Endpoints:${NC}"
    echo -e "  Network Service:  ${GREEN}ws://$HOST:$PORT${NC}"
    echo -e "  P2P Service:      ${GREEN}ws://$HOST:8081${NC}"
    echo -e "  Storage Service:  ${GREEN}ws://$HOST:8082${NC}"
    echo -e "  Monitoring:       ${GREEN}ws://$HOST:8083${NC}"
    echo ""
    echo -e "${BLUE}📱 Quick Start:${NC}"
    echo -e "  1. Open ${GREEN}http://$HOST:$FRONTEND_PORT${NC} in your browser"
    echo -e "  2. Explore the network visualization"
    echo -e "  3. Try P2P messaging and file sharing"
    echo -e "  4. Test emergency mode features"
    echo ""
    echo -e "${YELLOW}💡 Tips:${NC}"
    echo -e "  • Press Ctrl+C to stop all services"
    echo -e "  • Check logs in $CLOUDLESS_DIR/logs/"
    echo -e "  • Use --verbose for detailed logging"
    echo ""
}

# Stop all services
stop_services() {
    echo -e "${YELLOW}🛑 Stopping Cloudless Internet services...${NC}"
    
    # Kill Python processes
    pkill -f "main_server.py" 2>/dev/null || true
    pkill -f "python.*http.server" 2>/dev/null || true
    
    # Kill Node processes
    pkill -f "npm start" 2>/dev/null || true
    pkill -f "node.*http-server" 2>/dev/null || true
    
    echo -e "${GREEN}✅ All services stopped${NC}"
}

# Check service status
check_status() {
    echo -e "${YELLOW}🔍 Checking service status...${NC}"
    
    # Check backend
    if curl -s "http://$HOST:$PORT/api/status" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend services: RUNNING${NC}"
    else
        echo -e "${RED}❌ Backend services: STOPPED${NC}"
    fi
    
    # Check frontend
    if curl -s "http://$HOST:$FRONTEND_PORT/" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend server: RUNNING${NC}"
    else
        echo -e "${RED}❌ Frontend server: STOPPED${NC}"
    fi
    
    # Check processes
    echo ""
    echo -e "${BLUE}Running processes:${NC}"
    ps aux | grep -E "(main_server.py|http.server)" | grep -v grep || echo "No relevant processes found"
}

# Main startup function
start_platform() {
    print_banner
    check_dependencies
    
    echo -e "${BLUE}🚀 Starting Cloudless Internet Platform...${NC}"
    echo -e "   Mode: $([ "$DEMO_MODE" = "true" ] && echo "DEMO" || echo "PRODUCTION")"
    echo -e "   Host: $HOST:$PORT"
    echo -e "   Frontend: $HOST:$FRONTEND_PORT"
    echo ""
    
    # Setup
    create_directories
    generate_config
    install_python_deps
    
    if [ "$DEMO_MODE" = "true" ]; then
        install_node_deps
    fi
    
    # Start services
    start_frontend
    start_backend
    
    # Wait and show info
    wait_for_services
    print_service_info
    
    # Keep running
    echo -e "${BLUE}⏳ Platform is running... Press Ctrl+C to stop${NC}"
    
    # Handle shutdown gracefully
    trap 'stop_services; echo -e "\n${GREEN}👋 Goodbye!${NC}"; exit 0' INT TERM
    
    # Wait for signals
    while true; do
        sleep 1
    done
}

# Parse command line arguments
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--host)
                HOST="$2"
                shift 2
                ;;
            -p|--port)
                PORT="$2"
                shift 2
                ;;
            --frontend-port)
                FRONTEND_PORT="$2"
                shift 2
                ;;
            --demo)
                DEMO_MODE="true"
                shift
                ;;
            --production)
                DEMO_MODE="false"
                shift
                ;;
            --verbose)
                VERBOSE="true"
                shift
                ;;
            --stop)
                stop_services
                exit 0
                ;;
            --status)
                check_status
                exit 0
                ;;
            --help|-h)
                print_usage
                exit 0
                ;;
            *)
                echo -e "${RED}❌ Unknown option: $1${NC}"
                print_usage
                exit 1
                ;;
        esac
    done
}

# Script entry point
main() {
    parse_args "$@"
    start_platform
}

# Run main function
main "$@"