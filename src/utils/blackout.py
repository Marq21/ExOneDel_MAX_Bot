"""Временные окна полного отключения приёма кодов (праздники, техработы).

Периоды задаются в конфиге, раздел "blackout_periods":
    {"start": "2026-12-31T00:00:00", "end": "2027-01-03T00:00:00", "message": "..."}

Правила:
- Время московское (Europe/Moscow), как в расписании приёма.
- Интервал полуоткрытый [start, end): end НЕ входит в окно.
  end = 2027-01-03T00:00:00 → бот работает ровно с 00:00:00 3 января.
- message необязателен, без него — DEFAULT_BLACKOUT_MESSAGE.
- Админы обходят окно так же, как расписание (проверка в schedule).
- Конфиг перечитывается каждые 30 с — окно включается/отменяется без рестарта.
"""
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from src.utils.config_loader import ConfigLoader

logger = logging.getLogger(__name__)

MOSCOW_TZ = ZoneInfo("Europe/Moscow")

DEFAULT_BLACKOUT_MESSAGE = (
    "<b>Приём кодов временно приостановлен.</b>\n"
    "Пожалуйста, отправьте код позже — бот скоро возобновит работу."
)


def _parse_moscow_datetime(value) -> datetime | None:
    """ISO-дата из конфига. Наивные значения считаем московскими."""
    try:
        dt = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        logger.error("Blackout period has invalid datetime: %r", value)
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=MOSCOW_TZ)
    return dt.astimezone(MOSCOW_TZ)


def _normalize_now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(MOSCOW_TZ)
    if now.tzinfo is None:
        return now.replace(tzinfo=MOSCOW_TZ)
    return now.astimezone(MOSCOW_TZ)


def get_active_blackout(now: datetime | None = None) -> dict | None:
    """Возвращает активное окно отключения или None. Битые записи пропускаются."""
    now = _normalize_now(now)
    for period in ConfigLoader.get_config().get("blackout_periods", []):
        if not isinstance(period, dict):
            logger.warning("Skipping malformed blackout period: %r", period)
            continue
        start = _parse_moscow_datetime(period.get("start"))
        end = _parse_moscow_datetime(period.get("end"))
        if start is None or end is None:
            continue
        if start >= end:
            logger.warning("Blackout period start >= end: %r", period)
            continue
        if start <= now < end:
            return period
    return None


def is_blackout_active(now: datetime | None = None) -> bool:
    return get_active_blackout(now) is not None


def get_blackout_message(now: datetime | None = None) -> str | None:
    """Заготовленный текст активного окна или None (окна нет)."""
    period = get_active_blackout(now)
    if period is None:
        return None
    message = period.get("message")
    if isinstance(message, str) and message.strip():
        return message
    return DEFAULT_BLACKOUT_MESSAGE