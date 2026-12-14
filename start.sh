#!/bin/bash
# InkWell - Cross-platform startup script for Linux/macOS

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# Colors
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
GRAY='\033[0;90m'
NC='\033[0m' # No Color

NO_BROWSER=false
BACKEND_ONLY=false
FRONTEND_ONLY=false

for arg in "$@"; do
    case $arg in
        --no-browser) NO_BROWSER=true ;;
        --backend-only) BACKEND_ONLY=true ;;
        --frontend-only) FRONTEND_ONLY=true ;;
    esac
done

echo -e "${CYAN}Starting InkWell...${NC}"

# Check if a port is in use
port_in_use() {
    lsof -i:"$1" >/dev/null 2>&1
}

# Wait for a service to be ready
wait_for_service() {
    local url=$1
    local name=$2
    local timeout=${3:-30}
    
    echo -ne "   Waiting for ${name}..."
    local elapsed=0
    while [ $elapsed -lt $timeout ]; do
        if curl -sf "$url" >/dev/null 2>&1; then
            echo -e " ${GREEN}OK${NC}"
            return 0
        fi
        echo -ne "${GRAY}.${NC}"
        sleep 2
        elapsed=$((elapsed + 2))
    done
    echo -e " ${RED}FAIL${NC}"
    return 1
}

# Check for Ollama
if ! port_in_use 11434; then
    echo -e "${YELLOW}Starting Ollama...${NC}"
    ollama serve &
    OLLAMA_PID=$!
    wait_for_service "http://127.0.0.1:11434" "Ollama" 20
else
    echo -e "${GREEN}Ollama running on 11434${NC}"
fi

# Model
if ! ollama list 2>/dev/null | grep -q "gemma3:4b"; then
    echo -e "${YELLOW}Pulling gemma3:4b...${NC}"
    ollama pull gemma3:4b
else
    echo -e "${GREEN}Model gemma3:4b already present${NC}"
fi

# Backend
if [ "$FRONTEND_ONLY" = false ]; then
    if ! port_in_use 5000; then
        echo -e "${YELLOW}Starting backend...${NC}"
        cd "$PROJECT_ROOT/backend"
        if [ -d ".venv" ]; then
            PYTHON=".venv/bin/python"
        else
            PYTHON="python3"
        fi
        $PYTHON -m uvicorn app.main:app --host 127.0.0.1 --port 5000 --reload &
        BACKEND_PID=$!
        cd "$PROJECT_ROOT"
        wait_for_service "http://127.0.0.1:5000/api/health" "Backend" 45
    else
        echo -e "${GREEN}Backend already on 5000${NC}"
    fi
fi

# Frontend
if [ "$BACKEND_ONLY" = false ]; then
    if ! port_in_use 5173; then
        echo -e "${YELLOW}Starting frontend...${NC}"
        cd "$PROJECT_ROOT/frontend"
        if [ ! -d "node_modules" ]; then
            echo -e "   ${GRAY}Installing deps...${NC}"
            npm install
        fi
        npm run dev &
        FRONTEND_PID=$!
        cd "$PROJECT_ROOT"
        wait_for_service "http://127.0.0.1:5173" "Frontend" 60
    else
        echo -e "${GREEN}Frontend already on 5173${NC}"
    fi
fi

echo ""
echo -e "${CYAN}Ready!${NC}"
echo -e "   Journal: ${GRAY}http://127.0.0.1:5173/journal${NC}"
echo -e "   API: ${GRAY}http://127.0.0.1:5000/docs${NC}"
echo ""

if [ "$NO_BROWSER" = false ] && [ "$BACKEND_ONLY" = false ]; then
    if command -v xdg-open >/dev/null; then
        xdg-open "http://127.0.0.1:5173/journal" >/dev/null 2>&1 &
    elif command -v open >/dev/null; then
        open "http://127.0.0.1:5173/journal" >/dev/null 2>&1 &
    fi
fi

if [ "$BACKEND_ONLY" = false ] && [ "$FRONTEND_ONLY" = false ]; then
    echo -e "${GRAY}Ctrl+C to stop...${NC}"
    
    cleanup() {
        echo -e "\n${YELLOW}Stopping services...${NC}"
        [ -n "${BACKEND_PID:-}" ] && kill $BACKEND_PID 2>/dev/null || true
        [ -n "${FRONTEND_PID:-}" ] && kill $FRONTEND_PID 2>/dev/null || true
        [ -n "${OLLAMA_PID:-}" ] && kill $OLLAMA_PID 2>/dev/null || true
        echo -e "${CYAN}Bye!${NC}"
        exit 0
    }
    
    trap cleanup INT TERM
    wait
fi