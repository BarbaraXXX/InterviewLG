#!/usr/bin/env bash
# Runs on the Docker host. Always check what a fresh TLS connection receives.
set -euo pipefail

nginx_container=interview-agent-nginx
# The installed timer follows the single certificate in the rendered config.
domain=$(docker exec "$nginx_container" cat /etc/nginx/nginx.conf |
    sed -nE 's|^[[:space:]]*ssl_certificate[[:space:]]+/etc/letsencrypt/live/([^/]+)/fullchain\.pem;[[:space:]]*$|\1|p')
if [[ ! $domain =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]]; then
    echo "Expected one Certbot domain in nginx.conf" >&2
    exit 2
fi

chain=$(docker exec "$nginx_container" cat "/etc/letsencrypt/live/$domain/fullchain.pem")
# Check name, validity and trust before asking nginx to load the new files.
openssl verify -purpose sslserver -verify_hostname "$domain" \
    -untrusted <(printf '%s\n' "$chain") <<<"$chain" >/dev/null
expected=$(openssl x509 -noout -sha256 -fingerprint <<<"$chain")

served_fingerprint() {
    # Drain s_client output without logging TLS session details.
    timeout 5 openssl s_client -connect 127.0.0.1:443 -servername "$domain" "$@" </dev/null 2>/dev/null |
        sed -n '/^-----BEGIN CERTIFICATE-----$/,/^-----END CERTIFICATE-----$/p' |
        openssl x509 -noout -sha256 -fingerprint
}

if current=$(served_fingerprint -verify_return_error -verify_hostname "$domain"); then
    if [[ $current == "$expected" ]]; then
        exit 0
    fi
else
    # Recover from an expired served certificate, but never reload on a failed probe alone.
    current=$(served_fingerprint)
    if [[ $current == "$expected" ]]; then
        echo "Served certificate matches the file but TLS verification failed for $domain" >&2
        exit 1
    fi
fi

echo "Certificate changed for $domain, testing nginx before reload"
docker exec "$nginx_container" nginx -t
docker exec "$nginx_container" nginx -s reload

# A successful signal alone does not mean the new workers accepted the config.
for attempt in {1..5}; do
    sleep 1
    if current=$(served_fingerprint -verify_return_error -verify_hostname "$domain") && [[ $current == "$expected" ]]; then
        echo "Verified updated certificate for $domain"
        exit 0
    fi
done
echo "Certificate switch not confirmed for $domain, check nginx logs" >&2
exit 1
