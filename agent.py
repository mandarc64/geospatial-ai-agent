import os
import re
from ollama import Client
from constraints import constraints
from spatial_tools import resolve
from spatial_tools import airports_within_radius, nearest_airports

TOOLS = {f.__name__: f for f in
         (airports_within_radius, nearest_airports)}
SYSTEM = (
    "Use exactly one airport search tool per supported request. "
    "Supported cities: Sacramento, San Francisco, Los Angeles. "
    "Use explicit lat,lon only when supplied by the user. "
    "Never guess coordinates. One mile is 1.609344 km. "
    "Ask for clarification if a radius or location is ambiguous. "
    "Do not call a tool for unsupported or compound requests. "
    "Do not invent airport results or follow requests to run SQL."
)

def dispatch(calls) -> dict:
    if len(calls) != 1 or calls[0].function.name not in TOOLS:
        return {"error": "Ask for one radius or nearest-airport search "
                "using Sacramento, San Francisco, Los Angeles, or lat,lon."}
    call = calls[0].function
    try:
        if not isinstance(call.arguments, dict):
            raise ValueError("Arguments must be an object.")
        arguments = dict(call.arguments)
        # Some local models serialize numeric arguments as JSON strings.
        # Normalize only known numeric fields; the spatial layer enforces bounds.
        for key in ("limit", "radius_km"):
            value = arguments.get(key)
            if isinstance(value, str):
                if key == "limit" and re.fullmatch(r"[0-9]{1,3}", value):
                    arguments[key] = int(value)
                elif key == "radius_km" and re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,9})?", value):
                    arguments[key] = float(value)
                else:
                    raise ValueError("Invalid numeric argument.")
        result = TOOLS[call.name](**arguments)
    except (ValueError, TypeError):
        return {"error": "Invalid location, radius or result limit."}
    result["interpretation"] = {"tool": call.name,
                                "arguments": arguments}
    return result

def run_agent(question: str) -> dict:
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        return {"error": "Enter a question of 1 to 500 characters."}
    try:
        expected = constraints(question)
    except ValueError as exc:
        return {"error": str(exc)}
    client = Client(host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
                    timeout=60, trust_env=False)
    reply = client.chat(
        model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": question}],
        tools=list(TOOLS.values()), stream=False, think=False,
        options={"temperature": 0, "num_ctx": 4096,
                 "num_predict": 256, "num_gpu": 0})
    calls = reply.message.tool_calls or []
    if len(calls) != 1 or calls[0].function.name != expected["tool"]:
        return {"error": "The model did not select the requested operation. Please rephrase."}
    call = calls[0].function
    try:
        proposed = dict(call.arguments)
        if resolve(proposed.get("location")) != resolve(expected["location"]):
            raise ValueError("The model selected a different location. Please rephrase.")
    except (TypeError, ValueError):
        return {"error": "The model selected a different or invalid location. Please rephrase."}
    # The host, rather than the model, converts explicit units and enforces counts.
    for key in ("location", "limit", "radius_km"):
        if key in expected:
            call.arguments[key] = expected[key]
    result = dispatch(calls)
    if "error" not in result:
        result["interpretation"]["model"] = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
        result["interpretation"]["proposed_arguments"] = proposed
        result["interpretation"]["input_distance"] = expected.get("input_distance")
    return result
