#!/usr/bin/env bash
set -euo pipefail

STACK="${STACK:-vulkanstore-demo}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
REGION="$(aws configure get region)"
REGISTRY="${ACCOUNT}.dkr.ecr.${REGION}.amazonaws.com"

aws ecr get-login-password --region "${REGION}" \
  | docker login --username AWS --password-stdin "${REGISTRY}"

docker build -t vulkanstore-backend:latest "${ROOT}/app"
docker build -t vulkanstore-frontend:latest "${ROOT}/frontend"
docker tag vulkanstore-backend:latest "${REGISTRY}/vulkanstore-backend:latest"
docker tag vulkanstore-frontend:latest "${REGISTRY}/vulkanstore-frontend:latest"
docker push "${REGISTRY}/vulkanstore-backend:latest"
docker push "${REGISTRY}/vulkanstore-frontend:latest"

DB_PASSWORD="$(cat "${HOME}/.vulkanstore-db-password")"

aws cloudformation deploy \
  --stack-name "${STACK}" \
  --template-file "${ROOT}/iac/main.yaml" \
  --parameter-overrides \
    NombreEquipo=vulkanstore \
    Ambiente=demo \
    ContrasenaBD="${DB_PASSWORD}" \
    RolEjecucion=LabRole \
    Deseadas=1 \
  --capabilities CAPABILITY_NAMED_IAM \
  --no-fail-on-empty-changeset

aws cloudformation describe-stacks --stack-name "${STACK}" \
  --query "Stacks[0].Outputs" --output table
