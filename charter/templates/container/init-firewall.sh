#!/bin/bash
# The firewall of the container of a local run of Charter, after the script of the reference dev container of
# Claude Code. Each connection is refused, except loopback, DNS, the answers of allowed connections, and the
# connections out to the addresses of the hosts of the list. The list comes in CHARTER_HOSTS, the hosts separated
# by spaces, from container.hosts of the contract of the person.
set -euo pipefail

SET_NAME=charter-hosts
# A host outside the list: the last check ends with an error when the container reaches it.
OUTSIDE_HOST=example.com
BARE_HOST='^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$'

fail() {
  echo "firewall: $*" >&2
  exit 1
}

# 1. The list: one line of hosts, each a bare host name. This runs before any rule.
case "${CHARTER_HOSTS:-}" in
  *$'\n'*) fail "refused: CHARTER_HOSTS holds more than one line" ;;
esac
read -r -a HOSTS <<< "${CHARTER_HOSTS:-}"
[ "${#HOSTS[@]}" -gt 0 ] || fail "refused: CHARTER_HOSTS holds no host"
for host in "${HOSTS[@]}"; do
  [[ "$host" =~ $BARE_HOST ]] || fail "refused: not a bare host name: $host"
done

# 2. Each connection is refused: the policies of the three chains are DROP, for IPv4 and IPv6.
iptables -F
iptables -X
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP
# When ip6tables is present, a rule of IPv6 that fails ends the script, as a rule of IPv4 does: no way out over IPv6.
if command -v ip6tables >/dev/null 2>&1; then
  ip6tables -F || fail "failed: ip6tables -F"
  ip6tables -P INPUT DROP || fail "failed: the IPv6 policy of INPUT"
  ip6tables -P OUTPUT DROP || fail "failed: the IPv6 policy of OUTPUT"
  ip6tables -P FORWARD DROP || fail "failed: the IPv6 policy of FORWARD"
  ip6tables -A INPUT -i lo -j ACCEPT || fail "failed: the IPv6 loopback of INPUT"
  ip6tables -A OUTPUT -o lo -j ACCEPT || fail "failed: the IPv6 loopback of OUTPUT"
fi

# 3. Loopback, DNS, and the answers of allowed connections are open.
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 4. The addresses of the hosts of the list, in one ipset: the one other way out.
ipset destroy "$SET_NAME" 2>/dev/null || true
ipset create "$SET_NAME" hash:ip
for host in "${HOSTS[@]}"; do
  addresses=$(dig +short A "$host" | grep -E '^[0-9]{1,3}(\.[0-9]{1,3}){3}$' || true)
  [ -n "$addresses" ] || fail "the host has no address: $host"
  while read -r address; do
    ipset add -exist "$SET_NAME" "$address"
  done <<< "$addresses"
done
iptables -A OUTPUT -m set --match-set "$SET_NAME" dst -j ACCEPT
# Each other connection out ends at once, not after a time limit.
iptables -A OUTPUT -j REJECT --reject-with icmp-admin-prohibited

# 5. The check: a host outside the list is not reached.
if curl --silent --output /dev/null --connect-timeout 5 --max-time 10 "https://$OUTSIDE_HOST"; then
  fail "failed: $OUTSIDE_HOST is reached, a host outside the list"
fi
# On the error stream: the standard output of the container belongs to claude, and a program reads it as JSON.
echo "firewall: set; the container reaches only: ${HOSTS[*]}" >&2
