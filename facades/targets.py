import json
from datetime import datetime, timedelta

from adapters.macros import MacrosAdapter, MacrosServiceError
from factories.records import (
    burned_calories,
    create_activity_records,
    create_log_records,
    create_targets_response,
    create_user_records,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period

DAYS = {Period.DAY: 1, Period.WEEK: 7, Period.MONTH: 30}


class TargetsError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def read_json(path):
    with open(path, "r") as file:
        return json.loads(file.read())


class TargetsFacade:
    def __init__(self, macros=None):
        self.macros = macros or MacrosAdapter()

    def daily_targets(self, period):
        if period not in list(DAYS):
            raise TargetsError("period must be day, week or month")

        user = self._read_user()
        total = self._burned_total(period)
        weekly = self._weekly_calories(period, total)
        level = self._choose_level(weekly, user.gender)

        try:
            remote = self.macros.daily_targets(user, level)
        except MacrosServiceError as err:
            raise TargetsError(str(err), 502) from err

        return create_targets_response(
            period,
            total,
            weekly,
            level.value.replace("_", " "),
            remote["activity"],
            remote["daily_targets"],
            remote["bmr"],
            remote["tdee"],
        )

    def _read_user(self):
        try:
            user = read_json("data/user.json")
        except Exception as err:
            print("could not read user", err)
            raise TargetsError("user is not saved") from err

        fields = ("age", "gender", "weight_kg", "height_cm", "goal")
        if any(field not in user for field in fields):
            raise TargetsError("saved user is missing details")

        user = create_user_records(user)[0]
        if user.gender not in [item.value for item in Gender]:
            raise TargetsError("saved user gender is not supported")
        return user

    def _burned_total(self, period):
        now = datetime.now()
        start = now - timedelta(days=DAYS[period])

        try:
            logs = create_log_records(read_json("data/logs.json"))
        except Exception as err:
            print("could not read logs", err)
            logs = []

        activities = create_activity_records(read_json("data/activities.json"))
        per_hour = {row.name: row.calories_per_60_min for row in activities}

        total = 0
        for item in logs:
            when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
            if when < start or when > now:
                continue
            if item.type not in per_hour:
                print("skipping unknown activity", item.type)
                continue
            total += burned_calories(per_hour[item.type], float(item.minutes))
        return total

    def _weekly_calories(self, period, total):
        if period == Period.DAY:
            return total * 7
        if period == Period.WEEK:
            return total
        return int(round(total * 7 / 30))

    def _choose_level(self, weekly_calories, gender):
        level = ActivityLevel.NOT_ACTIVE
        for name in ActivityLevel:
            if weekly_calories >= LIFESTYLE_ACTIVITY[name][gender][MIN_CAL_PER_WEEK]:
                level = name
        return level
