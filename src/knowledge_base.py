
import json
from pathlib import Path

# Get the project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Path to the university information file
DATA_FILE = BASE_DIR / "data" / "university_info.json"


def load_knowledge_base():
    """Load real university information from JSON."""

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data

    except FileNotFoundError:
        print("Error: university_info.json was not found.")
        return {}

    except json.JSONDecodeError:
        print("Error: The JSON file contains invalid data.")
        return {}
