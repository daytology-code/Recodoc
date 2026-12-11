from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

from .config import ScheduleConfig


@dataclass(frozen=True)
class ScheduleEvent:
    action: str
    label: str
    at: datetime
    is_last_session: bool = False


class Scheduler:
    """Minute-boundary scheduler with an injectable clock for deterministic operation."""

    def __init__(self, config: ScheduleConfig, timezone: str = "Asia/Seoul", clock: Callable[[], datetime] | None = None):
        self.config = config
        self.timezone = ZoneInfo(timezone)
        self.clock = clock or (lambda: datetime.now(self.timezone))
        self._fired: set[tuple[str, str, str]] = set()
        self._manual_suppressed: set[tuple[str, str, str]] = set()
        self._extensions: dict[str, datetime] = {}

    def manual_start(self, label: str = "MANUAL") -> ScheduleEvent:
        now = self._now()
        slot = self._slot_at(now)
        if slot:
            self._manual_suppressed.add((now.date().isoformat(), slot[0], "stop"))
            self._fired.add((now.date().isoformat(), slot[0], "start"))
        return ScheduleEvent("start", label, now)

    def extend(self, minutes: int, label: str | None = None) -> None:
        if minutes <= 0:
            raise ValueError("extension must be positive")
        now = self._now()
        slot = label or (self._slot_at(now) or ("PM", time(0)))[0]
        if slot in self._extensions:
            base = max(now, self._extensions[slot])
        else:
            slot_end_str = self.config.am_end if slot == "AM" else self.config.pm_end
            slot_end = datetime.combine(now.date(), time.fromisoformat(slot_end_str), self.timezone)
            base = max(now, slot_end)
        self._extensions[slot] = base + timedelta(minutes=minutes)

    def manual_stop(self) -> ScheduleEvent:
        now = self._now()
        slot = self._slot_at(now)
        label = slot[0] if slot else "MANUAL"
        if slot:
            key = (now.date().isoformat(), label, "stop")
            self._manual_suppressed.add(key)
            self._fired.add(key)
        self._extensions.pop(label, None)
        return ScheduleEvent("stop", label, now)

    def tick(self, now: datetime | None = None) -> list[ScheduleEvent]:
        current = self._now(now)
        if not self.config.enabled:
            return []
        weekday = current.weekday()  # 0=Mon .. 4=Fri, 5=Sat, 6=Sun
        if weekday == 6 and not self.config.sunday_enabled:
            return []

        events: list[ScheduleEvent] = []
        if weekday == 5:
            if not self.config.saturday_enabled:
                return []
            slots = (("AM", self.config.saturday_am_start, self.config.saturday_am_end, True),)
            pause_time_str = ""
        else:
            slots = (
                ("AM", self.config.am_start, self.config.am_end, False),
                ("PM", self.config.pm_start, self.config.pm_end, True),
            )
            pause_time_str = self.config.lunch_pause

        for label, start_s, end_s, is_last in slots:
            ext_end = self._extensions.get(label)
            if ext_end is not None and current >= ext_end:
                ext_key = (current.date().isoformat(), label, f"ext_stop:{ext_end.isoformat()}")
                if ext_key not in self._fired:
                    self._fired.add(ext_key)
                    self._extensions.pop(label, None)
                    events.append(ScheduleEvent("stop", label, current, is_last_session=is_last))
            for action, target in (("start", time.fromisoformat(start_s)), ("stop", time.fromisoformat(end_s))):
                key = (current.date().isoformat(), label, action)
                if current.hour != target.hour or current.minute != target.minute or key in self._fired or key in self._manual_suppressed:
                    continue
                if action == "stop" and ext_end is not None and current < ext_end:
                    self._fired.add(key)
                    continue
                self._fired.add(key)
                events.append(ScheduleEvent(action, label, current, is_last_session=is_last))

        if pause_time_str:
            pause_target = time.fromisoformat(pause_time_str)
            pause_key = (current.date().isoformat(), "LUNCH", "pause_pipeline")
            if current.hour == pause_target.hour and current.minute == pause_target.minute and pause_key not in self._fired:
                self._fired.add(pause_key)
                events.append(ScheduleEvent("pause_pipeline", "LUNCH", current))

        return events

    def _now(self, value: datetime | None = None) -> datetime:
        result = value or self.clock()
        return result.replace(tzinfo=self.timezone) if result.tzinfo is None else result.astimezone(self.timezone)

    def _slot_at(self, now: datetime) -> tuple[str, time] | None:
        local_time = now.timetz().replace(tzinfo=None)
        for label, start, end in (("AM", self.config.am_start, self.config.am_end), ("PM", self.config.pm_start, self.config.pm_end)):
            if time.fromisoformat(start) <= local_time <= time.fromisoformat(end):
                return label, time.fromisoformat(end)
        return None
