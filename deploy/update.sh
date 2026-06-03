#!/bin/bash
set -e
cd /srv/agent
git pull
source .venv/bin/activate
pip install -r requirements.txt --quiet
sudo systemctl restart agent-server
echo "Agent updated and restarted."
