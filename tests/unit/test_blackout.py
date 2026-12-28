"""Тесты праздничного отключения приёма кодов (blackout_periods)."""
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

import src.handlers.send_code as sc_module
import src.utils.blackout as blackout
import src.utils.code_acceptance_schedule as schedule
from src.utils.blackout import (
    DEFAULT_BLACKOUT_MESSAGE,
    MOSCOW_TZ,
    get_blackout_message,
    is_blackout_active,
)
from src.utils.code_acceptance_schedule import is_session_allowed_to_proceed

NY = {
    "start": "2026-12-31T00:00:00",
    "end": "2027-01-03T00:00:00",
    "message": "🎄 ТЕКСТ",
}


def _msk(*args):
    return datetime(*args, tzinfo=MOSCOW_TZ)


def _periods(monkeypatch, periods):
    monkeypatch.setattr(
        blackout.ConfigLoader, "get_config", lambda: {"blackout_periods": periods}
    )


class TestBlackoutWindow:
    @pytest.mark.parametrize("now, expected", [
        (_msk(2026, 12, 30, 23, 59, 59), False),  # до окна
        (_msk(2026, 12, 31, 0, 0, 0), True),      # start включается
        (_msk(2027, 1, 1, 12, 0), True),          # середина
        (_msk(2027, 1, 2, 23, 59, 59), True),     # последняя секунда
        (_msk(2027, 1, 3, 0, 0, 0), False),       # end исключается — бот работает
    ])
    def test_boundaries(self, monkeypatch, now, expected):
        _periods(monkeypatch, [NY])
        assert is_blackout_active(now) is expected

    def test_no_config_key(self, monkeypatch):
        monkeypatch.setattr(blackout.ConfigLoader, "get_config", lambda: {})
        assert is_blackout_active(_msk(2027, 1, 1)) is False

    def test_empty_list(self, monkeypatch):
        _periods(monkeypatch, [])
        assert is_blackout_active(_msk(2027, 1, 1)) is False

    def test_naive_now_treated_as_moscow(self, monkeypatch):
        _periods(monkeypatch, [NY])
        assert is_blackout_active(datetime(2027, 1, 1, 12, 0)) is True

    def test_multiple_periods(self, monkeypatch):
        past = {"start": "2026-01-01T00:00:00", "end": "2026-01-03T00:00:00"}
        _periods(monkeypatch, [past, NY])
        assert is_blackout_active(_msk(2027, 1, 1)) is True
        assert is_blackout_active(_msk(2026, 6, 1)) is False

    def test_invalid_dates_skipped(self, monkeypatch):
        _periods(monkeypatch, [{"start": "bad", "end": "worse"}, NY])
        assert is_blackout_active(_msk(2027, 1, 1)) is True

    def test_reversed_period_skipped(self, monkeypatch):
        _periods(monkeypatch, [{"start": "2027-01-03T00:00:00", "end": "2026-12-31T00:00:00"}])
        assert is_blackout_active(_msk(2027, 1, 1)) is False

    def test_malformed_entry_skipped(self, monkeypatch):
        _periods(monkeypatch, ["oops", NY])
        assert is_blackout_active(_msk(2027, 1, 1)) is True


class TestBlackoutMessage:
    def test_custom_message(self, monkeypatch):
        _periods(monkeypatch, [NY])
        assert get_blackout_message(_msk(2027, 1, 1)) == "🎄 ТЕКСТ"

    def test_default_when_missing(self, monkeypatch):
        _periods(monkeypatch, [{"start": NY["start"], "end": NY["end"]}])
        assert get_blackout_message(_msk(2027, 1, 1)) == DEFAULT_BLACKOUT_MESSAGE

    def test_none_when_inactive(self, monkeypatch):
        _periods(monkeypatch, [NY])
        assert get_blackout_message(_msk(2027, 1, 3)) is None


def _schedule_env(monkeypatch, *, blackout_active):
    """Понедельник 28.12.2026 12:00 МСК, рабочий день до 16:00, админ 999."""
    monkeypatch.setattr(
        schedule.ConfigLoader, "get_config",
        lambda: {"working_hours": {"monday": 16}, "admin_ids": [999]},
    )
    monkeypatch.setattr(schedule, "is_blackout_active", lambda now=None: blackout_active)
    dt = _msk(2026, 12, 28, 12, 0)

    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return dt.astimezone(tz) if tz else dt

    monkeypatch.setattr(schedule, "datetime", _Frozen)
    return dt


class TestScheduleIntegration:
    def test_blackout_overrides_working_hours(self, monkeypatch):
        _schedule_env(monkeypatch, blackout_active=True)
        assert is_session_allowed_to_proceed() is False

    def test_without_blackout_allowed(self, monkeypatch):
        _schedule_env(monkeypatch, blackout_active=False)
        assert is_session_allowed_to_proceed() is True

    def test_admin_bypasses_blackout(self, monkeypatch):
        _schedule_env(monkeypatch, blackout_active=True)
        assert is_session_allowed_to_proceed(user_id=999) is True
        assert is_session_allowed_to_proceed(user_id=123) is False

    def test_finish_blocked_during_blackout(self, monkeypatch):
        dt = _schedule_env(monkeypatch, blackout_active=True)
        assert is_session_allowed_to_proceed(int(dt.timestamp())) is False


class TestClosedMessage:
    def test_prefers_blackout(self, monkeypatch):
        monkeypatch.setattr(sc_module, "get_blackout_message", lambda: "🎄 ПРАЗДНИК")
        assert sc_module.get_schedule_message() == "🎄 ПРАЗДНИК"

    def test_falls_back_to_schedule(self, monkeypatch):
        monkeypatch.setattr(sc_module, "get_blackout_message", lambda: None)
        monkeypatch.setattr(sc_module, "format_working_hours_message", lambda: "РАСПИСАНИЕ")
        msg = sc_module.get_schedule_message()
        assert msg.startswith(sc_module.SCHEDULE_CLOSED_TITLE)
        assert "РАСПИСАНИЕ" in msg


@pytest.mark.asyncio
async def test_start_send_code_shows_blackout_message(monkeypatch):
    """Вход в сценарий в окно: праздничный текст, состояние не устанавливается."""
    manager = MagicMock()
    manager.is_allowed = MagicMock(return_value=True)
    monkeypatch.setattr(sc_module, "antispam_manager", manager)
    monkeypatch.setattr(sc_module, "is_session_allowed_to_proceed", lambda **kw: False)
    monkeypatch.setattr(sc_module, "get_blackout_message", lambda: "🎄 ПРАЗДНИК")

    event = MagicMock()
    event.callback.user.user_id = 99999
    event.callback.callback_id = "cb-1"
    event.bot.send_callback = AsyncMock()
    event.message.answer = AsyncMock()
    context = AsyncMock()

    await sc_module.start_send_code(event, context)

    event.message.answer.assert_awaited_once()
    call = event.message.answer.call_args
    text = call.kwargs.get("text") or (call.args[0] if call.args else "")
    assert text == "🎄 ПРАЗДНИК"
    context.set_state.assert_not_called()
    context.update_data.assert_not_called()