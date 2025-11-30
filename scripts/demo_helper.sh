#!/bin/bash
# Helper script for screen recording demo
# Automates common demo tasks

set -e

API_URL="${API_URL:-http://localhost:8000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}PhishNChips Demo Helper${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Function to check if service is running
check_service() {
    if curl -s "$API_URL/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} API is running at $API_URL"
        return 0
    else
        echo -e "${YELLOW}✗${NC} API is not running at $API_URL"
        return 1
    fi
}

# Function to test analyze endpoint
test_analyze() {
    local url="${1:-https://paypal-verify-account.tk/login}"
    echo -e "\n${BLUE}Testing /analyze endpoint...${NC}"
    echo -e "URL: $url"
    curl -s "$API_URL/analyze?url=$(echo "$url" | jq -sRr @uri)&use_ml=true" | jq '.'
}

# Function to submit test report
submit_report() {
    local url="${1:-https://paypal-verify-account.tk/login}"
    echo -e "\n${BLUE}Submitting report...${NC}"
    curl -s -X POST "$API_URL/report" \
        -H "Content-Type: application/json" \
        -d "{
            \"url\": \"$url\",
            \"region\": \"US\",
            \"use_ml_model\": true
        }" | jq '.'
}

# Function to search for URL
search_url() {
    local url="${1:-https://paypal-verify-account.tk/login}"
    echo -e "\n${BLUE}Searching for URL...${NC}"
    curl -s "$API_URL/search?url=$(echo "$url" | jq -sRr @uri)" | jq '.'
}

# Function to run throughput benchmark
run_throughput() {
    local total="${1:-1000}"
    local clients="${2:-10}"
    echo -e "\n${BLUE}Running throughput benchmark...${NC}"
    cd "$SCRIPT_DIR"
    python3 benchmark_throughput.py \
        --api-url "$API_URL" \
        --total-reports "$total" \
        --num-clients "$clients"
}

# Function to run fault tolerance demo
run_fault_tolerance() {
    echo -e "\n${BLUE}Running fault tolerance demo...${NC}"
    cd "$SCRIPT_DIR"
    python3 fault_tolerance_demo_script.py --api-url "$API_URL"
}

# Function to run performance monitor
run_performance_monitor() {
    local duration="${1:-30}"
    echo -e "\n${BLUE}Running performance monitor (${duration}s)...${NC}"
    cd "$SCRIPT_DIR"
    python3 performance_monitor.py \
        --api-url "$API_URL" \
        --duration "$duration"
}

# Function to run query latency test
run_query_latency() {
    local queries="${1:-100}"
    echo -e "\n${BLUE}Running query latency test...${NC}"
    cd "$SCRIPT_DIR"
    python3 measure_query_latency.py \
        --api-url "$API_URL" \
        --queries "$queries"
}

# Function to show cluster health
show_cluster_health() {
    echo -e "\n${BLUE}Cluster Health:${NC}"
    curl -s "$API_URL/cluster/health" | jq '.'
}

# Function to show API stats
show_stats() {
    echo -e "\n${BLUE}API Statistics:${NC}"
    curl -s "$API_URL/stats" | jq '.'
}

# Main menu
case "${1:-menu}" in
    check)
        check_service
        ;;
    analyze)
        test_analyze "$2"
        ;;
    report)
        submit_report "$2"
        ;;
    search)
        search_url "$2"
        ;;
    throughput)
        run_throughput "${2:-1000}" "${3:-10}"
        ;;
    fault)
        run_fault_tolerance
        ;;
    monitor)
        run_performance_monitor "${2:-30}"
        ;;
    latency)
        run_query_latency "${2:-100}"
        ;;
    health)
        show_cluster_health
        ;;
    stats)
        show_stats
        ;;
    all)
        echo -e "${BLUE}Running full demo sequence...${NC}\n"
        check_service || exit 1
        test_analyze
        submit_report
        search_url
        show_cluster_health
        show_stats
        ;;
    menu|*)
        echo "Usage: $0 [command] [args...]"
        echo ""
        echo "Commands:"
        echo "  check                    - Check if API is running"
        echo "  analyze [url]            - Test /analyze endpoint"
        echo "  report [url]             - Submit a test report"
        echo "  search [url]             - Search for URL in ES"
        echo "  throughput [total] [clients] - Run throughput benchmark"
        echo "  fault                   - Run fault tolerance demo"
        echo "  monitor [duration]       - Run performance monitor"
        echo "  latency [queries]        - Run query latency test"
        echo "  health                  - Show cluster health"
        echo "  stats                   - Show API statistics"
        echo "  all                     - Run full demo sequence"
        echo ""
        echo "Examples:"
        echo "  $0 check"
        echo "  $0 analyze 'https://suspicious-site.tk/login'"
        echo "  $0 report 'https://test-site.tk'"
        echo "  $0 throughput 1000 10"
        echo "  $0 all"
        ;;
esac

