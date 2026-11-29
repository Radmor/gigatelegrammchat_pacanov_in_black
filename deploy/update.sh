#!/usr/bin/env bash
# Обновление бота на сервере до последней версии из GitHub.
# Запускать от root:  bash /home/bot/gigabot/deploy/update.sh
set -euo pipefail

sudo -u bot -i bash -c '
  cd ~/gigabot
  git pull --ff-only
  ~/.local/bin/uv pip install -q -r requirements.txt
'

# Если поменялся файл службы, обновляем и его
if ! cmp -s /home/bot/gigabot/deploy/gigabot.service /etc/systemd/system/gigabot.service; then
  cp /home/bot/gigabot/deploy/gigabot.service /etc/systemd/system/gigabot.service
  systemctl daemon-reload
fi

systemctl restart gigabot
sleep 2
systemctl --no-pager --lines=5 status gigabot
