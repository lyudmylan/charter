#!/bin/bash
# The entry of the container of a local run of Charter. It starts as root: it sets the firewall, ends the container
# when the firewall fails, and then starts claude, with the arguments of the command, as the user agent. setpriv
# drops root and each capability and sets the limit no new privileges, so no way leads back to root. No option of the
# container tool gives the limit: this script sets it, and the proof line below ends the container when it is absent.
set -euo pipefail

FIREWALL=/usr/local/lib/charter/init-firewall.sh
AGENT_USER=agent
AGENT_HOME=/agent
WORKSPACE=/workspace

if ! "$FIREWALL"; then
  echo "entry: the firewall failed; the container ends and no agent starts" >&2
  exit 1
fi

# The agent takes the uid and the gid of the owner of the clone, so it can change the files of the clone and git
# does not refuse the repo as of another owner. An owner of uid 0 gives the user agent: the agent is never root.
# What the container shows as that owner depends on the computer:
# - Linux with a rootful engine: the clone shows the uid of the person, the agent takes it, and each file that the
#   agent writes belongs to the person.
# - Linux with rootless Docker or Podman: the clone shows uid 0, the agent runs as agent, which maps to a sub-uid of
#   the person, and cannot write the clone; a local run needs a rootful engine there.
# - A Mac, with Docker Desktop or the container tool of Apple: the tool shares the folder of the computer and gives
#   each file that the agent writes to the person on the Mac, whatever uid the container shows.
AGENT_UID=$(stat -c %u "$WORKSPACE")
AGENT_GID=$(stat -c %g "$WORKSPACE")
if [ "$AGENT_UID" -eq 0 ] || [ "$AGENT_GID" -eq 0 ]; then
  AGENT_UID=$(id -u "$AGENT_USER")
  AGENT_GID=$(id -g "$AGENT_USER")
fi
chown -R "$AGENT_UID:$AGENT_GID" "$AGENT_HOME"

# The proof line. The command starts through it: it reads NoNewPrivs from the status of its own process, and when the
# value is not 1, it prints one line and ends with exit code 1, so no agent and no check command starts.
PROVE='grep -q "^NoNewPrivs:[[:space:]]*1$" /proc/self/status || { echo "entry: the limit no new privileges is absent; no command starts" >&2; exit 1; }'

export HOME="$AGENT_HOME" USER="$AGENT_USER" LOGNAME="$AGENT_USER"

# The second form, for a check command of a local run: `--check COMMAND` runs the one command with sh -c in place of
# claude, as the same user and after the same firewall.
if [ "${1:-}" = "--check" ]; then
  if [ "$#" -ne 2 ]; then
    echo "entry: --check takes one command" >&2
    exit 2
  fi
  exec setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID" --clear-groups \
    --inh-caps=-all --bounding-set=-all --no-new-privs -- \
    sh -c "$PROVE"'; exec "$@"' sh sh -c "$2"
fi

exec setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID" --clear-groups \
  --inh-caps=-all --bounding-set=-all --no-new-privs -- \
  sh -c "$PROVE"'; exec "$@"' sh claude "$@"
