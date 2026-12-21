# Сборка и развёртывание приложения на Flask

Лабораторная работа по непрерывной интеграции и доставке приложений (CI/CD).

В работе рассматривается выпуск новой версии приложения и откат к предыдущей. Сборка и тестирование выполняются в GitHub Actions. После проверки в Trivy Docker-образ публикуется в GitHub Container Registry. Для локального развёртывания Docker Compose загружает образ из релизного репозитория Artifactory.

## Локальный запуск

```bash
python -m pip install -r app/requirements-dev.txt
python -m flask --app app/app.py run --port 8000
```

Приложение доступно по адресу http://localhost:8000. Запрос `GET /` возвращает название сервиса и его версию. Для проверки доступности используется `GET /health`.

## Проверка кода и запуск тестов

```bash
python -m ruff check app
python -m pytest -q
```

[Задание к лабораторной работе](https://github.com/vladoky/pipeline-lab-students)
