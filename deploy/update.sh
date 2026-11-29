#!/usr/bin/env bash
# Обновление бота на сервере до последней версии из GitHub.
# Запускать от root:  bash /home/bot/gigabot/deploy/update.sh
set -euo pipefail

APP=/home/bot/gigabot

# git pull и зависимости — от имени пользователя bot
sudo -u bot -H bash -c "cd $APP && git pull --ff-only && /home/bot/.local/bin/uv pip install -q -r requirements.txt"

# Если поменялся файл службы, обновляем и его
if ! cmp -s "$APP/deploy/gigabot.service" /etc/systemd/system/gigabot.service; then
  cp "$APP/deploy/gigabot.service" /etc/systemd/system/gigabot.service
  systemctl daemon-reload
fi

systemctl restart gigabot
sleep 2
systemctl --no-pager --lines=5 status gigabot
