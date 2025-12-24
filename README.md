# Домашнее задание 5. Модификация DAG в Airflow для уведомлений о выводе новой модели в продакшен

**Автор:** *Лаврухина Виктория*

Домашняя работа в рамках модуля «Продвинутая оркестрация и инфраструктура как код».
Цель — освоить базовые принципы проектирования автоматизированного конвейера переобучения модели с использованием оркестрации и инфраструктуры как кода.

---

## Структура репозитория
```
MLOps_HW5
├── dags/
│   └── ml_retrain_pipeline.py        # Основной DAG (обучение, валидация, ветвление, деплой, уведомление)
│
├── infra/
│   └── terraform/
│       ├── main.tf                   # Минимальная IaC-конфигурация
│       ├── providers.tf              # Провайдер (local / aws / yandex / etc.)
│       ├── variables.tf              # Переменные (bucket, env, model_version и т.п.)
│       └── outputs.tf                # Выходные значения
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # CI: проверка DAG + terraform validate
│
├── screenshots/
│   ├── deploy_model.png             # Успешное выполнение ветки деплоя в Airflow UI
|   ├── deploy_model_log.png         # Логи задачи deploy_model с указанием версии модели
│   ├── skip_deploy.png              # Сценарий с неудовлетворительной метрикой (деплой пропущен)
|   ├── notify_success.png           # Успешное выполнение задачи notify_success в Airflow UI
|   ├── notify_success_log.png       # Логи задачи notify_success (отправка уведомления)
|   └── tg_notification.png          # Скриншот Telegram-уведомления о выводе модели в продакшен
│
├── .env.example                      # Пример env-переменных
├── .gitignore                        # Исключение секретов, логов, Airflow и Terraform артефактов
├── pyproject.toml                    # Конфигурация инструментов качества кода
├── README.md                         # Краткое описание решения
└── requirements.txt                  # Python-зависимости
```

---

## Описание решения

В проекте реализован DAG `ml_retrain_pipeline`, который включает следующие этапы:

1. Загрузка и подготовка данных  
2. Обучение модели  
3. Оценка качества модели  
4. Условный деплой модели в продакшен  
5. Уведомление о выводе новой версии модели

Деплой и уведомление выполняются **только при удовлетворительных метриках качества**.

---
## Airflow
Комманда запуска Airflow
```
docker compose up -d
```
Airflow UI доступен по адресу: http://localhost:8080

---
## Логика работы DAG

- После шага `evaluate_model` вычисляется метрика качества модели.
- Если `metric >= threshold`, выполняется:
  - `deploy_model`
  - `notify_success`
- Если `metric < threshold`, деплой блокируется, и выполняется `skip_deploy`.

Ветвление реализовано с помощью `BranchPythonOperator`.

![](screenshots/deploy_model.png)
**Рис. 1.** Успешное выполнение задачи `deploy_model` при удовлетворительных метриках качества модели.

![](screenshots/deploy_model_log.png)
**Рис. 2.** Логи задачи `deploy_model`, подтверждающие вывод модели в продакшен с указанием версии из переменной окружения (`MODEL_VERSION`).

![](screenshots/skip_deploy.png)
**Рис. 3.** Сценарий с неудовлетворительной метрикой качества: деплой модели заблокирован, выполнена ветка `skip_deploy`.

---
## Переменные окружения

Все ключевые параметры передаются через переменные окружения:

| Переменная | Описание |
|-----------|----------|
| `MODEL_VERSION` | Версия модели, выводимой в продакшен |
| `METRIC_VALUE` | Значение метрики (для демонстрации логики) |
| `METRIC_THRESHOLD` | Порог качества модели |
| `TELEGRAM_BOT_TOKEN` | Токен Telegram-бота |
| `TELEGRAM_CHAT_ID` | Chat ID для отправки уведомлений |

Пример `.env`:
```env
MODEL_VERSION=v2.3.1
METRIC_VALUE=0.85
METRIC_THRESHOLD=0.80
TELEGRAM_BOT_TOKEN=xxx:yyy
TELEGRAM_CHAT_ID=123456789
```
---
## Уведомления
Уведомление реализовано через Telegram Bot API.
Задача `notify_success` отправляет сообщение вида:
```text
Новая модель в продакшене!
Версия: v2.3.1
```
Уведомление срабатывает только после успешного выполнения `deploy_model`.

![](screenshots/notify_success.png)
**Рис. 5.** Успешное выполнение задачи `notify_success` в Airflow UI после деплоя модели.

![](screenshots/notify_success_log.png)
**Рис. 6.** Логи задачи `notify_success`, подтверждающие отправку уведомления и использование версии модели из переменной окружения (`MODEL_VERSION`).

![](screenshots/tg_notification.png)
**Рис. 7.** Telegram-уведомление о выводе новой версии модели в продакшен.

---
## IaC (Terraform)
Минимальная инфраструктура описана в каталоге `infra/terraform` и демонстрирует подход Infrastructure as Code.

Используемые ресурсы:

* `local_file` — генерация конфигурационного файла

* `null_resourc`e — имитация provisioning шага

Запуск Terraform:
```
cd infra/terraform
terraform init
terraform validate
terraform plan -var="environment=dev" -var="model_version=v2.3.1"
terraform apply -auto-approve -var="environment=dev" -var="model_version=v2.3.1"
```

---
## CI/CD
В проекте настроен CI-pipeline (GitHub Actions), который выполняет:

1. Проверку Python-кода (`ruff`)

2. Проверку синтаксиса DAG-файлов

3. `terraform fmt` и `terraform validate`

Это позволяет автоматически проверять корректность DAG и IaC-конфигурации при каждом изменении.

---
## Результат

В рамках задания:

* реализован DAG с условной логикой

* подключены уведомления о деплое

* использованы переменные окружения

* показан подход IaC с Terraform

* настроен CI для проверки пайплайна