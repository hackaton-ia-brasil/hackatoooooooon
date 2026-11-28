#!/usr/bin/env bash
# Sobe o túnel ngrok para o backend (porta 8000) usando NGROK_AUTHTOKEN e NGROK_DOMAIN do .env.
# Uso (na raiz do repo, com o backend já rodando): ./tunel.sh
set -euo pipefail
cd "$(dirname "$0")"
set -a; source .env; set +a
: "${NGROK_AUTHTOKEN:?Preencha NGROK_AUTHTOKEN no .env}"
: "${NGROK_DOMAIN:?Preencha NGROK_DOMAIN no .env}"
echo "Túnel: https://${NGROK_DOMAIN}  ->  localhost:8000"
exec ngrok http --url="${NGROK_DOMAIN}" 8000
