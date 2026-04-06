#!/bin/bash

set -e

echo "🧹 1. Vaciando buckets S3..."

aws s3 rm s3://logidata-franky-bronze --recursive || true
aws s3 rm s3://logidata-franky-silver --recursive || true
aws s3 rm s3://logidata-franky-gold --recursive || true

echo "💣 2. Destruyendo infraestructura..."
terraform -chdir=infra destroy -auto-approve

echo "✅ Infraestructura eliminada"
