from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from facades.calories_app import CaloriesAppFacade
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_request,
    create_activity_response,
    create_error,
    create_log_request,
    create_log_response,
    create_log_row,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_request,
    create_weekly_goal_reached,
)
from models.enums import Gender
from rules.business_rules import BusinessRulesService
from singleton.requests import Requests

app = Flask(__name__)
facade = CaloriesAppFacade()
business_rules = BusinessRulesService()


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(asdict(create_error("body must be a json object"))), 400

    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return jsonify(asdict(create_error("type and minutes are required"))), 400

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error("minutes must be a number"))), 400

    if minutes <= 0:
        return jsonify(asdict(create_error("minutes must be greater than 0"))), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    incoming = create_log_request(activity_type, minutes)

    activities = facade.get_activities()

    found = None
    for row in activities:
        if row.name == incoming.type:
            found = row
            break

    if found is None:
        return jsonify(asdict(create_error("unknown activity"))), 400

    calories = burned_calories(found.calories_per_60_min, incoming.minutes)

    logs = facade.get_logs()

    logged_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    entry = create_log_row(incoming.type, incoming.minutes, logged_at)
    logs.append(entry)

    facade.update_logs(logs)

    print("saved", entry, "burned", calories)

    week_start = datetime.now() - timedelta(days=7)
    week_total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > datetime.now():
            continue
        catalog = facade.get_activities()
        per_hour = None
        for row in catalog:
            if row.name == item.type:
                per_hour = row.calories_per_60_min
                break
        if per_hour is None:
            continue
        week_total = week_total + burned_calories(per_hour, float(item.minutes))

    notices = facade.get_notices()

    notices.append(
        create_activity_logged(entry.type, entry.minutes, calories, entry.logged_at)
    )
    if week_total >= 500:
        notices.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)

    facade.update_notices(notices)

    response = create_log_response(
        entry.type,
        entry.minutes,
        calories,
        entry.logged_at,
        week_total,
        500,
        week_total >= 500,
    )
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    logs = facade.get_logs()

    if len(logs) == 0:
        return jsonify(asdict(create_error("nothing to undo"))), 400

    removed = logs.pop()
    facade.update_logs(logs)
    print("undid", removed)
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    notices = facade.get_notices()
    return jsonify([asdict(row) for row in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    print("got a stats request")
    requests = Requests.get_instance()
    response = create_request_stats_response(
        requests.count, requests.last_path, requests.last_seconds
    )
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities = facade.get_activities()
    responses = [
        create_activity_response(row.name, row.calories_per_60_min)
        for row in activities
    ]
    return jsonify([asdict(response) for response in responses])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(asdict(create_error("body must be a json object"))), 400

    name = body.get("name")
    calories_per_60_min = body.get("calories_per_60_min")
    if name is None or calories_per_60_min is None:
        return jsonify(
            asdict(create_error("name and calories_per_60_min are required"))
        ), 400

    if not isinstance(name, str) or name.strip() == "":
        return jsonify(asdict(create_error("name must be a non-empty string"))), 400

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify(
            asdict(create_error("calories_per_60_min must be a number"))
        ), 400

    if calories_per_60_min <= 0:
        return jsonify(
            asdict(create_error("calories_per_60_min must be greater than 0"))
        ), 400

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    incoming = create_activity_request(name, calories_per_60_min)

    activities = facade.get_activities()

    for row in activities:
        if row.name == incoming.name:
            return jsonify(asdict(create_error("activity already exists"))), 400

    entry = create_activity_record(incoming.name, incoming.calories_per_60_min)
    activities.append(entry)

    facade.update_activities(activities)

    print("saved activity", entry)
    response = create_activity_response(entry.name, entry.calories_per_60_min)
    return jsonify(asdict(response)), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    print("got a calories request", request.args)
    incoming = create_period_request(request.args.get("period"))
    window = business_rules.resolve_period_window(incoming.period)
    if window is None:
        return jsonify(asdict(create_error("period must be day, week or month"))), 400

    total, matched = business_rules.sum_burned_calories(
        facade.get_activities(),
        facade.get_logs(),
        window.start,
        window.end,
        announce_unknown=True,
    )

    builder = CaloriesResponseBuilder()
    builder.set_window(window.period, window.start, window.end)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    print("got a save user request", request.args)
    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return jsonify(
            asdict(
                create_error("age, gender, weight_kg, height_cm and goal are required")
            )
        ), 400

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return jsonify(
            asdict(create_error("age, weight_kg and height_cm must be numbers"))
        ), 400

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return jsonify(
            asdict(create_error("age, weight_kg and height_cm must be greater than 0"))
        ), 400

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()
    if gender not in [item.value for item in Gender]:
        return jsonify(asdict(create_error("gender must be male or female"))), 400

    goal = goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return jsonify(asdict(create_error("goal must be lose, maintain or gain"))), 400

    incoming = create_user_request(age, gender, weight_kg, height_cm, goal)
    saved = create_user_profile_response(
        incoming.age,
        incoming.gender,
        incoming.weight_kg,
        incoming.height_cm,
        incoming.goal,
    )

    facade.update_user(saved)

    print("saved user", saved)
    return jsonify(asdict(saved)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    return _daily_targets()


def _daily_targets():
    print("got a targets request", request.args)
    incoming = create_period_request(request.args.get("period"))
    window = business_rules.resolve_period_window(incoming.period)
    if window is None:
        return jsonify(asdict(create_error("period must be day, week or month"))), 400

    user = facade.get_user()
    if user is None:
        return jsonify(asdict(create_error("user is not saved"))), 400

    fields = ("age", "gender", "weight_kg", "height_cm", "goal")
    if any(field not in user for field in fields):
        return jsonify(asdict(create_error("saved user is missing details"))), 400

    saved_user = facade.get_user_record(user)
    if saved_user.gender not in [item.value for item in Gender]:
        return jsonify(asdict(create_error("saved user gender is not supported"))), 400

    total, _ = business_rules.sum_burned_calories(
        facade.get_activities(),
        facade.get_logs(),
        window.start,
        window.end,
        announce_unknown=True,
    )
    weekly = business_rules.scale_weekly_calories(window.period, total)
    level = business_rules.choose_lifestyle(weekly, saved_user.gender)

    targets = facade.get_targets(saved_user, level)
    if not targets:
        return jsonify(asdict(create_error("could not load daily targets"))), 502

    response = create_targets_response(
        window.period,
        total,
        weekly,
        level.value.replace("_", " "),
        targets[0]["activity"],
        targets[0]["daily_targets"],
        targets[0]["bmr"],
        targets[0]["tdee"],
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
