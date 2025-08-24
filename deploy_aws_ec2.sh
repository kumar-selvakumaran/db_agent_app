#!/usr/bin/env bash
set -euo pipefail


# YOU HAVE TO CHECK IF IT ALREADY EXISTS, IF IT DOES, SKIP THE COPY.
# mkdir -p ~/.ssh
# cp database_app_v02.pem ~/.ssh/
# chmod 400 ~/.ssh/database_app_v02.pem   

# --- Settings you can tweak ---
KEY="$HOME/.ssh/database_app_v02.pem"
USER="ubuntu"
APP_DIR="app"
# ------------------------------

# Check local prerequisites
for bin in scp ssh; do
  command -v "$bin" >/dev/null 2>&1 || {
    echo "Error: '$bin' is not installed on this machine." >&2
    exit 1
  }
done

# Ask user for the EC2 Public DNS and export as env var
read -rp "Enter AWS EC2 Public DNS (e.g. ec2-xx-xx-xx-xx.compute-1.amazonaws.com): " AWS_EC2_PUBLIC_DNS
if [[ -z "${AWS_EC2_PUBLIC_DNS}" ]]; then
  echo "Error: AWS_EC2_PUBLIC_DNS cannot be empty." >&2
  exit 1
fi
export AWS_EC2_PUBLIC_DNS

# Validate SSH key and app dir
if [[ ! -f "$KEY" ]]; then
  echo "Error: SSH key '$KEY' not found in the current directory." >&2
  exit 1
fi
if [[ ! -d "$APP_DIR" ]]; then
  echo "Error: App directory '$APP_DIR' not found in the current directory." >&2
  exit 1
fi

echo ">> Copying '$APP_DIR' to $USER@$AWS_EC2_PUBLIC_DNS:~/ ..."
scp -i "$KEY" -r "$APP_DIR" "$USER@$AWS_EC2_PUBLIC_DNS:~/"

echo ">> Installing Docker on remote host (running ~/app/install_docker.sh) ..."
ssh -i "$KEY" "$USER@$AWS_EC2_PUBLIC_DNS" 'chmod +x ~/app/install_docker.sh && ~/app/install_docker.sh'

echo ">> Building image and starting services with docker compose ..."

ssh -i "$KEY" "$USER@$AWS_EC2_PUBLIC_DNS" 'cd ~/app && docker-compose up --build -d'

echo
echo "✅ Deployment commands finished."
echo "👉 Visit: http://${AWS_EC2_PUBLIC_DNS}:8501/"
