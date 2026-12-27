from dataclasses import dataclass
from datetime import datetime

from factories.records import create_log_row
from models.enums import Period


@dataclass
class LoggedSession:
    entry: object
    calories: int
    week_total: int
    logs: list
    notices: list


@dataclass
class UndoneLog:
    removed: object
    logs: list


class LogSessionCommand:
    def __init__(self, rules, activity_type, minutes):
        self.rules = rules
        self.activity_type = activity_type
        self.minutes = minutes
        self.entry = None

    def execute(self, activities, logs, notices):
        calories = self.rules.calculate_calories(
            activities, self.activity_type, self.minutes
        )
        if calories is None:
            return None

        now = datetime.now()
        logged_at = now.strftime("%Y-%m-%dT%H:%M:%S")
        self.entry = create_log_row(self.activity_type, self.minutes, logged_at)
        logs.append(self.entry)

        window = self.rules.resolve_period_window(Period.WEEK, now)
        week_total, _ = self.rules.sum_burned_calories(
            activities, logs, window.start, window.end, announce_unknown=False
        )
        notices.extend(self.rules.build_notices(self.entry, calories, week_total))
        return LoggedSession(self.entry, calories, week_total, logs, notices)


class UndoLogCommand:
    def __init__(self):
        self.removed = None

    def execute(self, logs):
        if len(logs) == 0:
            return None
        self.removed = logs.pop()
        return UndoneLog(self.removed, logs)
