from dataclasses import asdict

from adapters.database import DatabaseAdapter
from adapters.macros import MacrosAdapter, MacrosServiceError
from factories.records import (
    create_activity_records,
    create_log_records,
    create_notice_records,
    create_user_records,
)


class CaloriesAppFacade:
    """One place for everything outside the app: files and the macros service."""

    def __init__(self, database=None, macros=None):
        self.database = database or DatabaseAdapter()
        self.macros = macros or MacrosAdapter()

    def get_activities(self):
        return create_activity_records(self.database.read("activities"))

    def get_logs(self):
        try:
            return create_log_records(self.database.read("logs"))
        except Exception as err:
            print("could not read logs", err)
            return []

    def get_notices(self):
        try:
            return create_notice_records(self.database.read("notices"))
        except Exception as err:
            print("could not read notices", err)
            return []

    def get_user(self):
        """Return the saved user as a dictionary, or None."""
        try:
            return self.database.read("user")
        except Exception as err:
            print("could not read user", err)
            return None

    def get_user_record(self, user):
        return create_user_records(user)[0]

    def update_activities(self, activities):
        self.database.write("activities", [asdict(row) for row in activities])

    def update_logs(self, logs):
        self.database.write("logs", [asdict(row) for row in logs])

    def update_notices(self, notices):
        self.database.write("notices", [asdict(row) for row in notices])

    def update_user(self, user):
        self.database.write("user", asdict(user))

    def get_targets(self, user, level):
        """Return a one-item list, or an empty list if the service fails."""
        try:
            return [self.macros.daily_targets(user, level)]
        except MacrosServiceError:
            return []
