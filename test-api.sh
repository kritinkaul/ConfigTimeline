#!/bin/bash

# Quick API test script

API="http://localhost:8000"

echo "Testing API..."
echo ""

# Basic health check
echo "Health:"
curl -s "$API/" | jq .

# Get services
echo -e "\nServices:"
curl -s "$API/services" | jq .

# Get current config
echo -e "\nCurrent config (user-service/production):"
curl -s "$API/configs/user-service/production" | jq '.configs[] | .config_key'

# Search
echo -e "\nSearch (pool_size):"
curl -s "$API/configs/search?q=pool_size" | jq '.count'

echo -e "\nDone. Visit http://localhost:8000/docs for full API docs."
