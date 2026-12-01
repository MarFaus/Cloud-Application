#!/usr/bin/env bash
set -Eeuo pipefail
CONFIG="/etc/cloud-application/network-policy-lr43.env"
UFW="/usr/sbin/ufw"
if [[ "$EUID" -ne 0 ]]; then
    echo "Run this script as root"
    exit 1
fi
if [[ ! -r "$CONFIG" ]]; then
    echo "Configuration file not found"
    exit 1
fi
if [[ ! -x "$UFW" ]]; then
    echo "UFW is not installed"
    exit 1
fi
source "$CONFIG"
: "${LAB_IF:?Interface is not configured}"
: "${VM_LAB_IP:?Server IP is not configured}"
: "${CLIENT_IP:?Client IP is not configured}"
if ! ip link show "$LAB_IF" > /dev/null 2>&1; then
    echo "Network interface not found"
    exit 1
fi
if ! ip -4 -o addr show dev "$LAB_IF" \
    | awk '{print $4}' \
    | cut -d / -f 1 \
    | grep -Fxq "$VM_LAB_IP"; then
    echo "Server IP does not belong to LAB_IF"
    exit 1
fi
apply_policy() {
    if ! LC_ALL=C "$UFW" status \
        | grep -q '^Status: active'; then
        echo "UFW is inactive"
        echo "Review management access first"
        exit 1
    fi
    "$UFW" insert 1 deny in on "$LAB_IF" \
        from any \
        to "$VM_LAB_IP" \
        port 80 proto tcp \
        comment 'LR43 deny HTTP others'
    "$UFW" insert 1 deny in on "$LAB_IF" \
        from any \
        to "$VM_LAB_IP" \
        port 443 proto tcp \
        comment 'LR43 deny HTTPS others'
    "$UFW" insert 1 allow in on "$LAB_IF" \
        from "$CLIENT_IP" \
        to "$VM_LAB_IP" \
        port 80 proto tcp \
        comment 'LR43 allow HTTP client'
    "$UFW" insert 1 allow in on "$LAB_IF" \
        from "$CLIENT_IP" \
        to "$VM_LAB_IP" \
        port 443 proto tcp \
        comment 'LR43 allow HTTPS client'
    echo "Cloud Application policy applied"
    "$UFW" status numbered
}
remove_policy() {
    "$UFW" --force delete allow in on "$LAB_IF" \
        from "$CLIENT_IP" \
        to "$VM_LAB_IP" \
        port 443 proto tcp
    "$UFW" --force delete allow in on "$LAB_IF" \
        from "$CLIENT_IP" \
        to "$VM_LAB_IP" \
        port 80 proto tcp
    "$UFW" --force delete deny in on "$LAB_IF" \
        from any \
        to "$VM_LAB_IP" \
        port 443 proto tcp
    "$UFW" --force delete deny in on "$LAB_IF" \
        from any \
        to "$VM_LAB_IP" \
        port 80 proto tcp
    echo "LR43 network policy removed"
    "$UFW" status numbered
}
case "${1:-}" in
    apply)
        apply_policy
        ;;
    remove)
        remove_policy
        ;;
    status)
        "$UFW" status numbered
        ;;
    *)
        echo "Usage: $0 {apply|remove|status}"
        exit 2
        ;;
esac
