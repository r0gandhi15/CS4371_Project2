import assistant
from assistant import handle_user_message, empty_slots, REQUIRED_SLOTS

# Count every call_llm invocation (cache hits included), so retries are measurable
_count = {"llm_attempts": 0}
_orig_call_llm = assistant.call_llm
def _counting_call_llm(*args, **kwargs):
    _count["llm_attempts"] += 1
    return _orig_call_llm(*args, **kwargs)
assistant.call_llm = _counting_call_llm

ACTION_MAP = {"answer": "answer", "clarify": "ask_followup",
              "decline": "decline", "error": "error"}

def new_state():
    return {"slots": empty_slots()}

def run_turn(state, user_text):
    _count["llm_attempts"] = 0
    out = handle_user_message(user_text, state["slots"])      # message first, then slots
    state["slots"] = out["slots"]                             # keep details across turns
    action = ACTION_MAP.get(out["action"], out["action"])

    slots = dict(out["slots"])
    prefs = slots.get("preferences")                          # the assistant stores a string
    slots["preferences"] = [prefs] if isinstance(prefs, str) and prefs else []

    missing = []
    if action == "ask_followup":
        missing = [f for f in REQUIRED_SLOTS.get(out["intent"], [])
                   if out["slots"].get(f) is None]

    if action == "answer":
        answer_calls = max(_count["llm_attempts"] - 1, 1)     # first call is the request parser
        if out["passed_number_check"]:
            status = "passed_first" if answer_calls == 1 else "passed_retry"
        else:
            status = "table_only"
        retries = answer_calls - 1
    else:
        status, retries = "not_applicable", 0

    return {"reply": out["reply"], "action": action, "extracted": slots,
            "missing": missing,
            "number_check": {"status": status, "retries": retries}}