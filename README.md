# Персональный ИИ-ассистент в Telegram

Telegram-бот для кейса 1 «Персональный ИИ-ассистент» конкурса по разработке ИИ-агентов. Бот отвечает по-русски на текст и голосовые сообщения. Голосовое сообщение сначала распознаётся, затем бот присылает расшифровку и ответ. Для обоих запросов используется один выбранный бэкенд. В запрос к чат-модели также передаются текущая дата и время по Якутску.

Сдача проекта — 4 декабря 2026 года в 12:00, онлайн-защита в 16:00 по Якутску.

## Запуск в Docker

Понадобятся Git, Docker и Docker Compose. [Установка Docker Compose](https://docs.docker.com/compose/install/).

1. Отправьте `/newbot` в Telegram, задайте имя и username с окончанием `bot`, затем скопируйте токен. [@BotFather](https://t.me/BotFather).
2. Клонируйте репозиторий и создайте `.env`.

   ```sh
   git clone https://github.com/elieercap/gigatelegrammchat_pacanov_in_black.git
   cd gigatelegrammchat_pacanov_in_black
   cp .env.example .env
   ```

   В Windows PowerShell для копирования можно использовать `Copy-Item .env.example .env`.
3. Запишите токен в `BOT_TOKEN` и добавьте ключ выбранного бэкенда.
4. Соберите образ и запустите бота в фоне.

   ```sh
   docker compose up -d --build
   ```

В Telegram отправьте `/start`, затем текст или голосовое сообщение. Справка доступна по `/help`. Бот получает обновления через polling и работает без публикации входящих портов. Для локального запуска при работающем сервере используйте отдельный тестовый токен.

| Действие | Команда из корня проекта |
| --- | --- |
| Состояние контейнера | `docker compose ps -a` |
| Логи | `docker compose logs -f gigabot` |
| Применить изменения в `.env` | `docker compose up -d --force-recreate` |
| Остановить бота | `docker compose stop gigabot` |

### Локальная разработка с uv

Для запуска напрямую используйте тот же `.env`. Версия Python 3.14 указана в `.python-version`. [Установка uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv sync --locked
uv run --locked gigatelegrammchat-pacanov-in-black
```

## Выбор бэкенда

Оба бэкенда используют клиент `AsyncOpenAI`. При запуске бот читает `LLM_PROVIDER` из окружения или `.env`. Значение по умолчанию — `openrouter`. Compose передаёт настройки из `.env` контейнеру при запуске.

| `LLM_PROVIDER` | Ключ | Чат-модель по умолчанию | Распознавание речи |
| --- | --- | --- | --- |
| `openrouter` | `OPENROUTER_API_KEY` | `google/gemini-2.5-flash-lite` | `openai/gpt-transcribe` |
| `gigachat` | `TEAM_KEY` | `ai-sage/GigaChat3-10B-A1.8B` | `GigaChat/GigaASR` |

Для OpenRouter создайте API-ключ. Чат-модель и модель распознавания можно поменять через `OPENROUTER_MODEL` и `OPENROUTER_TRANSCRIPTION_MODEL`. Выбирайте модель распознавания с поддержкой OGG, формата голосовых сообщений Telegram. [Создание API-ключа](https://openrouter.ai/settings/keys), [каталог чат-моделей](https://openrouter.ai/models), [модели распознавания](https://openrouter.ai/collections/speech-to-text-models).

Для бэкенда Сбера укажите `LLM_PROVIDER=gigachat` и добавьте `TEAM_KEY` с ключом команды конкурса в свой `.env`. Запросы идут на `https://contest.ctai.dev/v1`. Чат-модель можно изменить через `GIGACHAT_MODEL`. Для существующих конфигураций также читается `MODEL`, если `GIGACHAT_MODEL` не задана.

Храните `.env` локально или на сервере. Он исключён из Git и из контекста сборки образа. При утечке токена Telegram перевыпустите его командой `/revoke` в @BotFather.

### Проверка API конкурса

Добавьте ключ команды в `TEAM_KEY` в своём `.env`. Скрипт проверяет квоту, список моделей, чат, вызов инструментов, синтез и распознавание речи.

```sh
docker compose run --rm --build gigabot python -m gigatelegrammchat_pacanov_in_black.check_api
```

Синтезированный `speech.wav` создаётся внутри временного контейнера. Чтобы сохранить его на компьютере, запустите проверку через `uv run --locked python -m gigatelegrammchat_pacanov_in_black.check_api`.

## Структура проекта

| Путь | Назначение |
| --- | --- |
| `src/gigatelegrammchat_pacanov_in_black/bot.py` | Команды и обработчики сообщений Telegram |
| `src/gigatelegrammchat_pacanov_in_black/backends.py` | Настройки бэкендов, запросы к чат-модели и распознавание речи |
| `src/gigatelegrammchat_pacanov_in_black/check_api.py` | Проверка API конкурса |
| `pyproject.toml`, `uv.lock` | Точка входа и зафиксированные зависимости |
| `.env.example` | Шаблон локальной конфигурации |
| `Dockerfile` | Сборка образа Python 3.14 на Alpine с зависимостями из `uv.lock` |
| `compose.yaml` | Запуск готового образа `gigabot` с настройками из `.env` |
| `compose.override.yaml` | Локальная сборка образа для `docker compose up -d --build` |
| `.github/workflows/deploy.yml` | Деплой через GitHub Actions |

## Развёртывание на сервере

| Окружение GitHub | Ветка | Каталог на сервере | Запуск деплоя |
| --- | --- | --- | --- |
| `development` | `dev` | `$HOME/gigabot-dev` | После push и успешной проверки |
| `production` | `main` | `$HOME/gigabot` | Вручную через Actions |

### Подготовка серверов

Для каждого окружения нужен SSH-пользователь с доступом к Docker Engine и плагину Compose. Проверьте под ним команды `docker compose version` и `docker info`. Серверу нужен исходящий доступ к `ghcr.io`, Telegram и API выбранного бэкенда. Используйте отдельный токен Telegram для каждого окружения, в том числе при размещении на одном сервере. [Установка Docker Engine на Ubuntu](https://docs.docker.com/engine/install/ubuntu/).

Создайте каталог нужного окружения и заполните его `.env` по шаблону `.env.example`. Укажите `BOT_TOKEN` и ключ выбранного бэкенда. Ограничьте доступ к файлу командой `chmod 600 .env` из этого каталога. Если прежний production работал под пользователем `bot`, выберите его для каталога `/home/bot/gigabot` и используйте имеющийся `.env`. Для ключа команды конкурса укажите `LLM_PROVIDER=gigachat`, чтобы сохранить бэкенд Сбера.

Если прежняя служба systemd `gigabot` ещё работает, остановите её перед первым запуском production-контейнера с тем же токеном.

```sh
sudo systemctl disable --now gigabot.service
```

### Development и выпуск в production

Workflow **Проверка и деплой** проверяет код и сборку образа в pull request и при push в `main`. Push в `dev` после проверки также публикует образ для `linux/amd64` и `linux/arm64` в `ghcr.io/elieercap/gigatelegrammchat_pacanov_in_black` и разворачивает его в `development`. После успешного запуска workflow сохраняет ссылку на образ с SHA-256 в артефакте `dev-release`.

Проверьте текст и голосовые сообщения в dev-боте. Затем откройте **Actions → Проверка и деплой → Run workflow**, выберите ветку `main` и запустите workflow. Production загрузит тот же образ из последнего успешного деплоя в `development` и запустит его с `compose.yaml` из `main`. Чтобы выпустить другую проверенную версию, укажите в `dev_run_id` ID нужного успешного запуска ветки `dev` из URL вида `…/actions/runs/123456789`. Такой запуск можно выбрать, пока доступен его артефакт.

На сервер передаётся файл `compose.yaml` и создаётся `.env.image` со ссылкой на образ. Настройки бота читаются из серверного `.env`. Для загрузки закрытого пакета используется временный токен GitHub Actions. Если пакет создан отдельно, предоставьте репозиторию доступ к нему в настройках пакета. [Документация GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).

### Управление контейнером

После первого успешного деплоя выполняйте команды из каталога нужного окружения.

| Действие | Команда |
| --- | --- |
| Состояние | `docker compose --env-file .env --env-file .env.image -f compose.yaml ps -a` |
| Логи | `docker compose --env-file .env --env-file .env.image -f compose.yaml logs -f gigabot` |
| Применить изменения в `.env` | `docker compose --env-file .env --env-file .env.image -f compose.yaml up -d --no-build --force-recreate` |
| Остановка | `docker compose --env-file .env --env-file .env.image -f compose.yaml stop gigabot` |

## Секреты GitHub Actions

Откройте **Settings → Environments** и создайте `development` и `production`. В каждом окружении добавьте три секрета через **Environment secrets → Add secret** и переменную через **Environment variables → Add variable**. В **Deployment branches and tags** разрешите только `dev` для `development` и только `main` для `production`. [Документация GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

| Настройка | Тип | Значение |
| --- | --- | --- |
| `DEPLOY_HOST` | Environment secret | IP-адрес или DNS-имя сервера для SSH на порту 22 |
| `DEPLOY_SSH_KEY` | Environment secret | Полное содержимое приватного SSH-ключа окружения |
| `DEPLOY_KNOWN_HOSTS` | Environment secret | Проверенная строка `known_hosts` для сервера окружения |
| `DEPLOY_USER` | Environment variable | Имя пользователя на сервере, например `bot` |

Если секреты production сейчас заданы на уровне репозитория, добавьте их исходные значения в окружение `production`, затем удалите копии уровня репозитория. Для `development` используйте свои учётные данные.

Для нового окружения создайте отдельный SSH-ключ без парольной фразы. В примере создаётся ключ для `development`.

```sh
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -f ~/.ssh/gigabot_dev_actions -C gigabot-dev-actions -N ''
```

На сервере добавьте содержимое публичного файла `~/.ssh/gigabot_dev_actions.pub` в `~/.ssh/authorized_keys` пользователя из `DEPLOY_USER`. Параметр `restrict` отключает перенаправление и выделение терминала. Для каталога `~/.ssh` используйте права `700`, для `authorized_keys` — `600`.

```text
restrict ssh-ed25519 AAAA... gigabot-dev-actions
```

Если прежний ключ был привязан к команде через `command="…"`, обновите его строку перед миграцией. Workflow передаёт сценарий обновления по SSH и запускает Bash от имени `DEPLOY_USER`.

Для `DEPLOY_KNOWN_HOSTS` возьмите публичный ключ самого сервера через доверенную консоль, например из `/etc/ssh/ssh_host_ed25519_key.pub`. Сохраните строку вида `HOST ssh-ed25519 ПУБЛИЧНЫЙ_КЛЮЧ_СЕРВЕРА`, где `HOST` совпадает с `DEPLOY_HOST`. Токены Telegram и ключи API храните в `.env` соответствующего окружения.

После настройки окружений опубликуйте workflow в обеих ветках. Push в `main` включит ручной запуск production, следующий push в `dev` запустит первый dev-деплой.

```sh
git push origin main
git push -u origin dev
```
