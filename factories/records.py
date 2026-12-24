from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)


def burned_calories(calories_per_60_min, minutes):
    return int(round(calories_per_60_min * minutes / 60))


def create_log_request(type, minutes):
    return LogRequest(type=type, minutes=minutes)


def create_activity_request(name, calories_per_60_min):
    return ActivityRequest(name=name, calories_per_60_min=calories_per_60_min)


def create_period_request(period):
    return PeriodRequest(period=period)


def create_user_request(age, gender, weight_kg, height_cm, goal):
    return UserRequest(
        age=age, gender=gender, weight_kg=weight_kg, height_cm=height_cm, goal=goal
    )


def create_log_row(type, minutes, logged_at):
    return LogRow(type=type, minutes=minutes, logged_at=logged_at)


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_logged(type, minutes, calories, at):
    return ActivityLogged(type=type, minutes=minutes, calories=calories, at=at)


def create_log_response(
    type, minutes, calories, logged_at, weekly_calories, weekly_goal, goal_reached
):
    return LogResponse(
        type=type,
        minutes=minutes,
        calories=calories,
        logged_at=logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=weekly_goal,
        goal_reached=goal_reached,
    )


def create_activity_response(name, calories_per_60_min):
    return ActivityResponse(name=name, calories_per_60_min=calories_per_60_min)


def create_calories_log(type, minutes, logged_at, calories):
    return CaloriesLog(
        type=type, minutes=minutes, logged_at=logged_at, calories=calories
    )


def create_user_profile_response(age, gender, weight_kg, height_cm, goal):
    return UserProfileResponse(
        age=age, gender=gender, weight_kg=weight_kg, height_cm=height_cm, goal=goal
    )


def create_targets_response(
    period,
    calories_burned,
    weekly_calories,
    activity_level,
    activity,
    daily_targets,
    bmr,
    tdee,
):
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=daily_targets,
        bmr=bmr,
        tdee=tdee,
    )


def create_request_stats_response(count, last_path, last_seconds):
    return RequestStatsResponse(
        count=count, last_path=last_path, last_seconds=last_seconds
    )


def create_error(error):
    return ErrorResponse(error=error)


def create_macros_query(age, gender, weight_kg, height_cm, activity, goal):
    return MacrosQuery(
        age=age,
        gender=gender,
        weight_kg=weight_kg,
        height_cm=height_cm,
        activity=activity,
        goal=goal,
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(calories=calories, goal=500, at=at)


def create_log_records(rows):
    return [create_log_row(**row) for row in rows]


def create_activity_records(rows):
    return [create_activity_record(**row) for row in rows]


def create_notice_records(rows):
    records = []
    for row in rows:
        if row["event"] == "weekly_goal_reached":
            # Keep the goal stored in the file.
            records.append(WeeklyGoalReached(**row))
        else:
            records.append(ActivityLogged(**row))
    return records


def create_user_records(row):
    return [UserRecord(**row)]
