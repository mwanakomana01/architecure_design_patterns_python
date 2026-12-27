import json


class DatabaseAdapter:
    """Reads and writes the JSON files."""

    def read(self, name):
        with open("data/" + name + ".json", "r") as file:
            return json.loads(file.read())

    def write(self, name, value):
        with open("data/" + name + ".json", "w") as file:
            file.write(json.dumps(value, indent=2))
