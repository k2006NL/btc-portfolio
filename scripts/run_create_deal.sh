#!/bin/bash
set -e
docker compose down -v
docker compose up -d
sleep 5
python scripts/create_deal.py "$@"