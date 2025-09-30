#!/bin/bash

set -e

API_ENDPOINT="${API_ENDPOINT:-http://localhost:8000}"
KAFKA_SERVERS="${KAFKA_SERVERS:-localhost:9092}"

echo "AI Model Processing System - Health Check"
echo "============================================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check API health
check_api() {
    echo -n "API Service... "
    if curl -sf "$API_ENDPOINT/health" > /dev/null 2>&1; then
        echo -e "${GREEN} Healthy${NC}"
        return 0
    else
        echo -e "${RED} Unhealthy${NC}"
        return 1
    fi
}

# Check worker status
check_workers() {
    echo -n "Worker Status... "
    response=$(curl -sf "$API_ENDPOINT/api/workers/status" 2>/dev/null)
    if [ $? -eq 0 ]; then
        echo -e "${GREEN} Available${NC}"
        echo "$response" | jq -r '.data | to_entries[] | "  \(.key): \(.value.current_capacity) workers"'
        return 0
    else
        echo -e "${RED} Unavailable${NC}"
        return 1
    fi
}

# Check Kafka connectivity
check_kafka() {
    echo -n "Kafka Connectivity... "
    if command -v kafkacat &> /dev/null; then
        if kafkacat -L -b "$KAFKA_SERVERS" &> /dev/null; then
            echo -e "${GREEN} Connected${NC}"
            return 0
        fi
    else
        # Fallback: try telnet
        if timeout 5 bash -c "echo > /dev/tcp/${KAFKA_SERVERS%:*}/${KAFKA_SERVERS#*:}" 2>/dev/null; then
            echo -e "${GREEN} Reachable${NC}"
            return 0
        fi
    fi
    echo -e "${RED} Unreachable${NC}"
    return 1
}

# Check AWS resources
check_aws() {
    echo -n "AWS Resources... "
    if aws sts get-caller-identity &> /dev/null; then
        echo -e "${GREEN} Connected${NC}"
        return 0
    else
        echo -e "${YELLOW} Not configured${NC}"
        return 1
    fi
}

# Check disk space
check_disk() {
    echo -n "Disk Space... "
    usage=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$usage" -lt 80 ]; then
        echo -e "${GREEN} ${usage}% used${NC}"
        return 0
    elif [ "$usage" -lt 90 ]; then
        echo -e "${YELLOW} ${usage}% used${NC}"
        return 1
    else
        echo -e "${RED} ${usage}% used${NC}"
        return 1
    fi
}

# Check memory
check_memory() {
    echo -n "Memory... "
    if command -v free &> /dev/null; then
        usage=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100}')
        if [ "$usage" -lt 80 ]; then
            echo -e "${GREEN} ${usage}% used${NC}"
            return 0
        elif [ "$usage" -lt 90 ]; then
            echo -e "${YELLOW} ${usage}% used${NC}"
            return 1
        else
            echo -e "${RED} ${usage}% used${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW} Cannot check${NC}"
        return 1
    fi
}

# Main health check
main() {
    echo ""
    failures=0

    check_api || ((failures++))
    check_workers || ((failures++))
    check_kafka || ((failures++))
    check_aws || ((failures++))
    check_disk || ((failures++))
    check_memory || ((failures++))

    echo ""
    echo "========================================="

    if [ $failures -eq 0 ]; then
        echo -e "${GREEN} All systems operational${NC}"
        exit 0
    elif [ $failures -le 2 ]; then
        echo -e "${YELLOW}  Some issues detected ($failures)${NC}"
        exit 1
    else
        echo -e "${RED} Multiple failures detected ($failures)${NC}"
        exit 2
    fi
}

main "$@"
