import json
import re
import time
from groq import Groq

def init_client(api_key: str):
    return Groq(api_key=api_key)

def call_groq(client, prompt: str, system: str) -> str:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1
    )
    return response.choices[0].message.content

def extract_json(text: str) -> dict:
    text = re.sub(r"```json|```", "", text).strip()
    return json.loads(text)

def stage1_extract_intent(client, user_prompt: str) -> dict:
    system = """You are an intent extraction engine.
Output ONLY valid JSON. No explanation. No markdown. No code blocks."""

    prompt = f"""Extract intent from this app description:
"{user_prompt}"

Return JSON with this exact structure:
{{
  "app_name": "string",
  "app_type": "string",
  "features": ["list of features"],
  "entities": ["list of data entities like User, Contact, etc"],
  "roles": ["list of user roles"],
  "has_payments": false,
  "has_auth": true,
  "assumptions": ["list any assumptions you made"]
}}"""

    raw = call_groq(client, prompt, system)
    return extract_json(raw)

def stage2_design_architecture(client, intent: dict) -> dict:
    system = """You are a software architect.
Output ONLY valid JSON. No explanation. No markdown. No code blocks."""

    prompt = f"""Given this app intent:
{json.dumps(intent, indent=2)}

Design the app architecture. Return JSON:
{{
  "pages": ["list of page names"],
  "api_modules": ["list of API modules needed"],
  "db_entities": ["list of DB entities"],
  "auth_type": "jwt",
  "role_permissions": {{
    "role_name": ["list of allowed actions"]
  }}
}}"""

    raw = call_groq(client, prompt, system)
    return extract_json(raw)

def stage3_generate_schemas(client, intent: dict, architecture: dict) -> dict:
    system = """You are a schema generation engine.
Output ONLY valid JSON. No explanation. No markdown. No code blocks.
Be strict. Be complete. Be consistent across all layers."""

    prompt = f"""Given:
Intent: {json.dumps(intent, indent=2)}
Architecture: {json.dumps(architecture, indent=2)}

Generate complete schemas. Return this exact JSON structure:
{{
  "database": {{
    "tables": [
      {{
        "name": "table_name",
        "fields": [
          {{"name": "id", "type": "uuid", "primary_key": true}},
          {{"name": "field_name", "type": "string", "required": true}}
        ],
        "relations": []
      }}
    ]
  }},
  "api": {{
    "endpoints": [
      {{
        "path": "/resource",
        "method": "GET",
        "auth_required": true,
        "roles": ["admin"],
        "table": "table_name",
        "request_body": {{}},
        "response": {{}}
      }}
    ]
  }},
  "ui": {{
    "pages": [
      {{
        "name": "PageName",
        "route": "/route",
        "components": ["ComponentName"],
        "roles": ["admin", "user"],
        "api_calls": ["/endpoint"]
      }}
    ]
  }},
  "auth": {{
    "type": "jwt",
    "roles": [],
    "permissions": {{}}
  }}
}}"""

    raw = call_groq(client, prompt, system)
    return extract_json(raw)

def stage4_refine(client, schemas: dict, errors: list) -> dict:
    if not errors:
        return schemas

    system = """You are a schema repair engine.
Output ONLY valid JSON. No explanation. No markdown. No code blocks.
Fix ONLY the reported errors. Keep everything else the same."""

    prompt = f"""Fix these errors in the schema:
Errors: {json.dumps(errors, indent=2)}

Current schema:
{json.dumps(schemas, indent=2)}

Return the complete corrected schema as valid JSON."""

    raw = call_groq(client, prompt, system)
    return extract_json(raw)

def run_pipeline(user_prompt: str, api_key: str, progress_callback=None) -> dict:
    start = time.time()
    retries = 0
    client = init_client(api_key)

    def update(msg):
        if progress_callback:
            progress_callback(msg)

    update("Stage 1: Extracting intent...")
    intent = stage1_extract_intent(client, user_prompt)

    update("Stage 2: Designing architecture...")
    architecture = stage2_design_architecture(client, intent)

    update("Stage 3: Generating schemas...")
    schemas = stage3_generate_schemas(client, intent, architecture)

    full_output = {
        "intent": intent,
        "architecture": architecture,
        **schemas
    }

    update("Stage 4: Validating + repairing...")
    from validator import validate
    errors = validate(full_output)

    if errors:
        retries += 1
        update(f"Found {len(errors)} issue(s), repairing...")
        repaired = stage4_refine(client, schemas, errors)
        full_output.update(repaired)
        errors_after = validate(full_output)
    else:
        errors_after = []

    full_output["_meta"] = {
        "latency_seconds": round(time.time() - start, 2),
        "retries": retries,
        "validation_errors_before": errors,
        "validation_errors_after": errors_after,
        "status": "success" if not errors_after else "partial"
    }

    return full_output