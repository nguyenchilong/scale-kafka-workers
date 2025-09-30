#!/bin/bash

set -e

API_ENDPOINT="${API_ENDPOINT:-http://localhost:8000}"
CONCURRENT_REQUESTS=10
TEST_DURATION=60
OUTPUT_DIR="load-test-results"

echo "AI Model Processing System - Load Test"
echo "=========================================="
echo "API Endpoint: $API_ENDPOINT"
echo "Concurrent Requests: $CONCURRENT_REQUESTS"
echo "Test Duration: ${TEST_DURATION}s"
echo ""

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Create test data
create_test_job() {
    local job_id=$1
    local worker_type=$2
    local file_size=$3

    cat <<EOF
{
  "job_id": "load-test-${job_id}",
  "job_name": "load_test_job_${job_id}",
  "file_location": "s3://test-bucket/test-file-${job_id}.pt",
  "file_size": ${file_size},
  "metadata": {
    "test": true,
    "worker_type": "${worker_type}"
  }
}
EOF
}

# Submit jobs function
submit_jobs() {
    local count=$1
    local worker_type=$2

    echo "Submitting $count jobs to $worker_type workers..."

    for i in $(seq 1 $count); do
        file_size=$((RANDOM % 1000000000 + 100000000))
        job_data=$(create_test_job "$i" "$worker_type" "$file_size")

        curl -X POST "$API_ENDPOINT/api/jobs/submit" \
            -H "Content-Type: application/json" \
            -d "$job_data" \
            -w "\n" \
            -s -o /dev/null &

        # Stagger requests slightly
        sleep 0.1
    done

    wait
    echo "Submitted $count jobs"
}

# Worker status check
check_worker_status() {
    echo "Checking worker status..."

    response=$(curl -s "$API_ENDPOINT/api/workers/status")
    echo "$response" | jq '.' > "$OUTPUT_DIR/worker-status-$(date +%s).json"

    echo "$response" | jq -r '.data | to_entries[] | "\(.key): \(.value.current_capacity)/\(.value.desired_capacity) workers"'
}

# Performance metrics
measure_response_time() {
    local endpoint=$1

    start_time=$(date +%s%N)
    curl -s -o /dev/null "$API_ENDPOINT$endpoint"
    end_time=$(date +%s%N)

    response_time=$(( (end_time - start_time) / 1000000 ))
    echo $response_time
}

# Stress test - submit many jobs
stress_test() {
    echo ""
    echo "Running stress test..."

    local start_time=$(date +%s)
    local end_time=$((start_time + TEST_DURATION))
    local request_count=0
    local success_count=0
    local error_count=0

    while [ $(date +%s) -lt $end_time ]; do
        for i in $(seq 1 $CONCURRENT_REQUESTS); do
            worker_type=$(shuf -n1 -e gpu cpu memory)
            job_data=$(create_test_job "$request_count" "$worker_type" "1000000")

            response=$(curl -X POST "$API_ENDPOINT/api/jobs/submit" \
                -H "Content-Type: application/json" \
                -d "$job_data" \
                -w "%{http_code}" \
                -s -o /dev/null)

            request_count=$((request_count + 1))

            if [ "$response" = "200" ]; then
                success_count=$((success_count + 1))
            else
                error_count=$((error_count + 1))
            fi

        done &

        sleep 1
    done

    wait

    echo ""
    echo "Stress Test Results:"
    echo "  Total Requests: $request_count"
    echo "  Successful: $success_count"
    echo "  Errors: $error_count"
    echo "  Success Rate: $(awk "BEGIN {printf \"%.2f\", ($success_count/$request_count)*100}")%"
}

# Measure endpoint performance
performance_test() {
    echo ""
    echo "⚡ Performance Test..."

    endpoints=(
        "/health"
        "/api/workers/status"
        "/api/kafka/metrics"
    )

    for endpoint in "${endpoints[@]}"; do
        total_time=0
        iterations=10

        echo -n "Testing $endpoint... "

        for i in $(seq 1 $iterations); do
            response_time=$(measure_response_time "$endpoint")
            total_time=$((total_time + response_time))
        done

        avg_time=$((total_time / iterations))
        echo "Average: ${avg_time}ms"
    done
}

# Auto-scaling test
scaling_test() {
    echo ""
    echo "Auto-Scaling Test..."

    echo "Initial worker status:"
    check_worker_status

    echo ""
    echo "Submitting high load to trigger scaling..."
    submit_jobs 50 "gpu"

    echo ""
    echo "Waiting for scaling (60s)..."
    sleep 60

    echo "Worker status after load:"
    check_worker_status
}

# Main test execution
main() {
    echo "Starting load tests..."
    echo ""

    # Check API health
    echo "Checking API health..."
    if ! curl -sf "$API_ENDPOINT/health" > /dev/null; then
        echo "API is not responding at $API_ENDPOINT"
        exit 1
    fi
    echo "API is healthy"
    echo ""

    # Run tests
    check_worker_status
    performance_test
    submit_jobs 20 "gpu"
    submit_jobs 30 "cpu"
    submit_jobs 10 "memory"
    stress_test
    scaling_test

    # Final status
    echo ""
    echo "Final System Status:"
    check_worker_status

    echo ""
    echo "Load test completed!"
    echo "Results saved to: $OUTPUT_DIR"
}

# Run main function
main "$@"
