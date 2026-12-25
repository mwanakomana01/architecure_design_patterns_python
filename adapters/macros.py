import json
import urllib.parse
import urllib.request
from dataclasses import asdict

from factories.records import create_macros_query
from models.enums import ActivityLevel

URL = "https://calorieapiadmin.com/api/v1/public/calc/macros"

ACTIVITY_FOR_API = {
    ActivityLevel.NOT_ACTIVE: "sedentary",
    ActivityLevel.LITTLE_ACTIVITY: "lightly_active",
    ActivityLevel.MODERATE: "moderately_active",
    ActivityLevel.ACTIVE: "very_active",
    ActivityLevel.VERY_ACTIVE: "extra_active",
}


class MacrosServiceError(Exception):
    pass


class MacrosAdapter:
    def daily_targets(self, user, level):
        activity = ACTIVITY_FOR_API[level]
        query = create_macros_query(
            user.age, user.gender, user.weight_kg, user.height_cm, activity, user.goal
        )
        url = URL + "?" + urllib.parse.urlencode(asdict(query))
        print("calling", url)

        try:
            outgoing = urllib.request.Request(
                url, headers={"User-Agent": "calorie-lab/1.0"}
            )
            with urllib.request.urlopen(outgoing, timeout=10) as remote:
                payload = json.loads(remote.read().decode())
            return {
                "activity": activity,
                "daily_targets": payload["daily_targets"],
                "bmr": payload["bmr"],
                "tdee": payload["tdee"],
            }
        except Exception as err:
            print("macros api failed", err)
            raise MacrosServiceError("could not load daily targets") from err
