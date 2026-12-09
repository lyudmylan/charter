#!/bin/bash
# The entry of the container of a local run of Charter. It starts as root: it sets the firewall, ends the container
# when the firewall fails, and then starts claude, with the arguments of the command, as the user agent. setpriv
# drops root and each capability, and the container runs with no-new-privileges, so no way leads back to root.
set -euo pipefail

FIREWALL=/usr/local/lib/charter/init-firewall.sh
AGENT_USER=agent

if ! "$FIREWALL"; then
  echo "entry: the firewall failed; the container ends and no agent starts" >&2
  exit 1
fi

export HOME="/home/$AGENT_USER" USER="$AGENT_USER" LOGNAME="$AGENT_USER"
exec setpriv --reuid="$AGENT_USER" --regid="$AGENT_USER" --init-groups \
  --inh-caps=-all --bounding-set=-all -- claude "$@"
