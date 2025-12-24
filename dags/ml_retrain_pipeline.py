from __future__ import annotations

import logging
import os
from datetime import datetime

import requests
from airflow import DAG
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import BranchPythonOperator, PythonOperator

log = logging.getLogger(__name__)

# Версия модели из переменных окружения
MODEL_VERSION = os.getenv("MODEL_VERSION", "v1.0.0")

# Порог качества и метрика для демонстрации
METRIC_THRESHOLD = float(os.getenv("METRIC_THRESHOLD", "0.80"))
METRIC_VALUE = float(os.getenv("METRIC_VALUE", "0.85"))

# Telegram creds из env
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Загрузка и подготовка данных
def extract_data() -> None:
    log.info("Данные загружены / подготовлены")


# Обучение модели
def train_model() -> None:
    log.info("Модель обучена")


# Оценка качества модели
def evaluate_model() -> float:
    metric = METRIC_VALUE
    log.info("Оценка модели: metric=%.4f, threshold=%.4f", metric, METRIC_THRESHOLD)
    return metric


# Ветвление по метрике качества
def choose_path(**context) -> str:
    ti = context["ti"]
    metric = ti.xcom_pull(task_ids="evaluate_model")

    if metric is None:
        log.warning("Метрика не найдена в XCom. Блокируем деплой.")
        return "skip_deploy"

    if float(metric) >= METRIC_THRESHOLD:
        log.info("Метрика OK (%.4f >= %.4f). Разрешаем деплой.", float(metric), METRIC_THRESHOLD)
        return "deploy_model"

    log.info("Деплой заблокирован (%.4f < %.4f).", float(metric), METRIC_THRESHOLD)
    return "skip_deploy"


# Деплой модели в продакшен
def deploy_model() -> None:
    log.info("Деплоим модель в продакшен. Версия: %s", MODEL_VERSION)
    log.info("Модель %s выведена в продакшен", MODEL_VERSION)


# Уведомление о выводе модели в продакшен
def notify_success() -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID не заданы в переменных окружения")

    message = f"Новая модель успешно выведена в продакшен!\nВерсия: {MODEL_VERSION}"
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    resp = requests.get(url, params={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=20)

    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")

    log.info("Уведомление отправлено в Telegram. Версия: %s", MODEL_VERSION)


with DAG(
    dag_id="ml_retrain_pipeline",
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["hw5", "ml", "retrain"],
) as dag:
    t_extract = PythonOperator(task_id="extract_data", python_callable=extract_data)
    t_train = PythonOperator(task_id="train_model", python_callable=train_model)
    t_eval = PythonOperator(task_id="evaluate_model", python_callable=evaluate_model)

    t_branch = BranchPythonOperator(task_id="choose_path", python_callable=choose_path)

    t_deploy = PythonOperator(task_id="deploy_model", python_callable=deploy_model)
    t_skip = EmptyOperator(task_id="skip_deploy")

    t_notify = PythonOperator(task_id="notify_success", python_callable=notify_success)

    t_extract >> t_train >> t_eval >> t_branch
    t_branch >> t_deploy
    t_branch >> t_skip

    t_deploy >> t_notify
