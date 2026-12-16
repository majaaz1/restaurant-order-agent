"""Simulates TC1-TC3 with scripted LLM output and scripted cook/serve dice (no API calls).
Run: python test_agent.py
"""
import agent
from agent import Parsed

SCRIPT = {  # user text -> what the LLM would extract
    "what is the capital of france?": Parsed(intent="unrelated"),
    "4 burgers": Parsed(intent="order", dish="burger", quantity=4),
    "no thanks": Parsed(intent="reject"),
    "2 pasta": Parsed(intent="order", dish="pasta", quantity=2),
    "2 pizza": Parsed(intent="order", dish="pizza", quantity=2),
}
agent.extract = lambda text, state: SCRIPT[text]
agent.say = lambda situation, state: f"[LLM] {situation}"


def run(inputs, dice):
    """dice: sequence of True/False for each cook/serve roll in order."""
    dice = iter(dice)
    agent.roll_ok = lambda p: next(dice)
    state = {}
    for text in inputs:
        state = agent.turn(state, text)
        print(f"  You: {text}\n  Agent: {state['messages'][-1].content}  [status={state['status']}]")
        if state["final_result"]:
            break
    assert next(dice, None) is None, "not every scripted roll was used"
    print(f"  -> final={state['final_result']} order={state['order_retries']} "
          f"cook={state['cook_retries']} serve={state['serve_retries']}")
    return state


print("TC1: unrelated, partial, reject, unavailable -> END by order retries")
s = run(["what is the capital of france?", "4 burgers", "no thanks", "2 pasta"], [])
assert s["final_result"] == "FAILED" and s["order_retries"] == 0
print("TC1 PASS\n")

print("TC2: cook fail, cook ok, serve fail, re-cook ok, serve ok -> COMPLETED")
s = run(["2 pizza"], [False, True, False, True, True])
assert s["final_result"] == "COMPLETED"
print("TC2 PASS\n")

print("TC3: partial, reject, full order, cook fail, cook ok, serve fail, re-cook ok, serve fail -> FAILED")
s = run(["4 burgers", "no thanks", "2 pizza"], [False, True, False, True, False])
assert s["final_result"] == "FAILED" and s["cook_retries"] == 0
print("TC3 PASS")
