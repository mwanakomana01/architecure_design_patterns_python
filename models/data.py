from dataclasses import asdict, dataclass

from models.enums import Gender, Period


# Requests
@dataclass
class LogRequest:
    type: str
    minutes: float


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: float


@dataclass
class PeriodRequest:
    period: Period


@dataclass
class UserRequest:
    age: float
    gender: Gender
    weight_kg: float
    height_cm: float
    goal: str


# File records
@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: float


@dataclass
class LogRow:
    type: str
    minutes: float
    logged_at: str


@dataclass
class ActivityLogged:
    type: str
    minutes: float
    calories: int
    at: str
    event: str = "activity_logged"


@dataclass
class WeeklyGoalReached:
    calories: int
    goal: int
    at: str
    event: str = "weekly_goal_reached"


@dataclass
class UserRecord:
    age: float
    gender: Gender
    weight_kg: float
    height_cm: float
    goal: str


# Responses
@dataclass
class LogResponse:
    type: str
    minutes: float
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: float


@dataclass
class CaloriesLog:
    type: str
    minutes: float
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog]

    def to_dict(self):
        data = asdict(self)
        data["from"] = data.pop("window_from")
        return data


@dataclass
class UserProfileResponse:
    age: float
    gender: Gender
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class TargetsResponse:
    period: Period
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: dict
    bmr: float
    tdee: float


@dataclass
class RequestStatsResponse:
    count: int
    last_path: str
    last_seconds: float


@dataclass
class ErrorResponse:
    error: str


@dataclass
class MacrosQuery:
    age: float
    gender: Gender
    weight_kg: float
    height_cm: float
    activity: str
    goal: str
