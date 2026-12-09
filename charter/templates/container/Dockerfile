# The image of a local run of Charter: Claude Code, the firewall, the tools of the repo, and a user that is not root.
# charter-container build writes this file into the folder of the person and builds the image from that folder.
# The clone of the repo is not in the image: charter-container run mounts it at /workspace.
FROM node:22-bookworm-slim

# The tools of the firewall (iptables, ipset, and dig to resolve the hosts of the list), curl for its last check,
# git for the agent, and util-linux for setpriv, which drops root in the entry script.
RUN apt-get update \
 && apt-get install --yes --no-install-recommends \
      ca-certificates curl dnsutils git iproute2 ipset iptables util-linux \
 && rm -rf /var/lib/apt/lists/*

RUN npm install --global @anthropic-ai/claude-code

# The steps of the toolchain of the repo stand between the two marker lines. They run as root, at build time.
# charter:toolchain:start
%{toolchain}# charter:toolchain:end

# The user of the agent: not root, and no rule gives it root back. Its home folder is /agent, the AGENT_HOME of the
# entry script. It is not under the folder of the home folders of the image: the text patterns of an organization
# can name that folder as private material, and then each line that names a path under it fails a check.
RUN useradd --create-home --home-dir /agent --uid 1001 --user-group --shell /bin/bash agent

COPY init-firewall.sh entry.sh /usr/local/lib/charter/
RUN chmod 0755 /usr/local/lib/charter/init-firewall.sh /usr/local/lib/charter/entry.sh

WORKDIR /workspace
# The entry script starts as root, because the firewall needs it, and starts claude as the user agent.
ENTRYPOINT ["/usr/local/lib/charter/entry.sh"]
