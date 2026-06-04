import json
import jsonschema

SCHEMA = {
    "type": "object",
    "required": ["intent", "architecture", "database", "api", "ui", "auth"],
    "properties": {
        "intent": {"type": "object"},
        "architecture": {"type": "object"},
        "database": {
            "type": "object",
            "required": ["tables"],
            "properties": {
                "tables": {"type": "array"}
            }
        },
        "api": {
            "type": "object",
            "required": ["endpoints"],
            "properties": {
                "endpoints": {"type": "array"}
            }
        },
        "ui": {
            "type": "object",
            "required": ["pages"],
            "properties": {
                "pages": {"type": "array"}
            }
        },
        "auth": {"type": "object"}
    }
}

def validate(data: dict) -> list:
    errors = []
    try:
        jsonschema.validate(instance=data, schema=SCHEMA)
    except jsonschema.ValidationError as e:
        errors.append(f"Schema error: {e.message}")

    # Cross-layer consistency check
    db_tables = {t["name"] for t in data.get("database", {}).get("tables", [])}
    for ep in data.get("api", {}).get("endpoints", []):
        if "table" in ep and ep["table"] not in db_tables:
            errors.append(f"API endpoint '{ep['path']}' references unknown table '{ep['table']}'")

    return errors