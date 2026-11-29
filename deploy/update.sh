#!/usr/bin/env bash
# Обновление бота на сервере до последней версии из GitHub.
# Запускать от root:  bash /home/bot/gigabot/deploy/update.sh
# Этот же скрипт запускает GitHub Actions после каждого push в main.
set -euo pipefail

APP=/home/bot/gigabot

# git pull и зависимости — от имени пользователя bot
sudo -u bot -H bash -c "cd $APP && git pull --ff-only && /home/bot/.local/bin/uv pip install -q -r requirements.txt"
echo "Версия на сервере: $(sudo -u bot -H git -C "$APP" log -1 --format='%h %s (%an)')"

# Если поменялся файл службы, обновляем и его
if ! cmp -s "$APP/deploy/gigabot.service" /etc/systemd/system/gigabot.service; then
  cp "$APP/deploy/gigabot.service" /etc/systemd/system/gigabot.service
  systemctl daemon-reload
fi

since=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart gigabot

# Проверка: после перезапуска бот должен подключиться к Telegram.
# aiogram пишет в лог "Run polling for bot ..." (нужен уровень логирования INFO).
# grep без -q: с pipefail ранний выход grep -q даёт SIGPIPE у journalctl и ложный провал.
for _ in $(seq 1 30); do
  if journalctl -u gigabot --since "$since" --no-pager -q | grep "Run polling for bot" >/dev/null; then
    echo "✅ Бот перезапущен и подключился к Telegram"
    exit 0
  fi
  sleep 1
done

echo "❌ Бот не подключился к Telegram за 30 секунд. Последние логи:"
journalctl -u gigabot --since "$since" --no-pager -q | tail -n 40
exit 1
