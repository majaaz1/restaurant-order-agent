"""Restaurant order agent: LangGraph + Groq.

One graph run = one user turn. The graph stops at END either waiting for the
next user message (final_result == "") or finished (COMPLETED / FAILED), so the
same graph works in the CLI loop below and in the stateless web API.
"""
import random
from typing import Annotated, Literal, Optional, TypedDict

import groq
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel

MODEL = "openai/gpt-oss-120b"
MENU = {"biryani": 10, "pizza": 5, "burger": 3, "pasta": 0, "dosa": 8}  # dish -> stock
COOK_FAIL_P = SERVE_FAIL_P = 0.4

_client = None


def client():
    global _client
    _client = _client or groq.Groq()  # reads GROQ_API_KEY
    return _client


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    dish: str
    required_qty: int
    available_qty: str
    status: str
    order_retries: int
    cook_retries: int
    serve_retries: int
    final_result: str  # "" while running, then "COMPLETED" or "FAILED"


INITIAL = {"status": "AWAITING_ORDER", "order_retries": 3, "cook_retries": 2,
           "serve_retries": 2, "final_result": "", "dish": "", "required_qty": 0,
           "available_qty": "0"}


class Parsed(BaseModel):
    intent: Literal["order", "accept_partial", "reject", "unrelated"]
    dish: Optional[str] = None
    quantity: Optional[int] = None


def chat(system: str, user: str, json: bool = False) -> str:
    resp = client().chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"} if json else None,
    )
    return resp.choices[0].message.content


def extract(text: str, state: State) -> Parsed:
    pending = ""
    if state.get("status") == "PARTIAL":
        pending = (f"The user was offered a partial order of {state['available_qty']} "
                   f"{state['dish']} (they asked for {state['required_qty']}).")
    out = chat("You extract food orders for a restaurant. Reply with JSON only: "
               '{"intent": "order"|"accept_partial"|"reject"|"unrelated", "dish": string|null, "quantity": int|null}. '
               "Use 'order' with the dish (lowercase, singular, e.g. 'pizza') and quantity (default 1) when the "
               "user orders one dish; 'accept_partial' if they agree to a partial order offered earlier; "
               "'reject' if they decline it without naming a new dish; 'unrelated' for anything that is not "
               "food ordering. " + pending, text, json=True)
    return Parsed.model_validate_json(out)  # validate the LLM's JSON before the graph uses it


def say(situation: str, state: State) -> str:
    return chat("You are a friendly restaurant ordering assistant. Reply to the customer in 1-2 sentences.",
                f"Situation: {situation}\nOrder state: dish={state.get('dish')!r}, "
                f"qty={state.get('required_qty')}, status={state.get('status')}, "
                f"cook_retries_left={state.get('cook_retries')}, "
                f"serve_retries_left={state.get('serve_retries')}")


def roll_ok(fail_p: float) -> bool:
    return random.random() >= fail_p


def ai(text):
    return {"role": "assistant", "content": text}


# ---- nodes ----

def take_order(state: State):
    p = extract(state["messages"][-1].content, state)
    if p.intent == "order" and p.dish:
        return {"dish": p.dish.strip().lower(), "required_qty": p.quantity or 1, "status": "ORDER_RECEIVED"}
    if p.intent == "accept_partial" and state.get("status") == "PARTIAL":
        return {"required_qty": int(state["available_qty"]), "status": "CONFIRMED"}
    if p.intent == "reject" and state.get("status") == "PARTIAL":
        return {"status": "AWAITING_ORDER", "messages": [ai("No problem. What would you like to order instead?")]}
    return {"status": "UNRELATED"}


def order_confirm(state: State):
    avail = MENU.get(state["dish"], 0)
    req = state["required_qty"]
    status = "CONFIRMED" if avail >= req else "PARTIAL" if avail > 0 else "NOT_AVAILABLE"
    return {"available_qty": str(avail), "status": status}


def order_failed(state: State):
    left = state["order_retries"] - 1
    s = {**state, "order_retries": left}
    if left == 0:
        return {"order_retries": 0, "final_result": "FAILED", "status": "FAILED",
                "messages": [ai(say("Order attempts are exhausted. Apologise and end the conversation.", s))]}
    if state["status"] == "UNRELATED":
        msg = say("The user asked something unrelated to food. Say you are an AI agent for food "
                  "ordering, not a general-purpose assistant, and ask what they'd like to order.", s)
    elif state["status"] == "PARTIAL":
        msg = (f"Sorry, only {state['available_qty']} {state['dish']} available (you asked for "
               f"{state['required_qty']}). Reply 'yes' to take {state['available_qty']}, or order something else.")
    else:
        msg = f"Sorry, {state['dish']} is not available. Please order something else."
    return {"order_retries": left, "messages": [ai(msg + f" ({left} attempt(s) left)")]}


def cook(state: State):
    if roll_ok(COOK_FAIL_P):
        return {"status": "READY"}
    return {"status": "COOK_FAILED", "cook_retries": state["cook_retries"] - 1}


def serve(state: State):
    if roll_ok(SERVE_FAIL_P):
        s = {**state, "status": "COMPLETE"}
        return {"status": "COMPLETE", "final_result": "COMPLETED",
                "messages": [ai(say("The order was served. Tell the user their order is complete.", s))]}
    serve_left = state["serve_retries"] - 1
    if serve_left > 0 and state["cook_retries"] > 0:
        # a failed serve means re-cooking, which uses up one cook retry
        return {"status": "RECOOK", "serve_retries": serve_left, "cook_retries": state["cook_retries"] - 1}
    return {"status": "SERVE_FAILED", "serve_retries": serve_left}


def apologize(state: State):
    why = "cook retries exhausted" if state["cook_retries"] == 0 else "serve retries exhausted"
    return {"final_result": "FAILED", "status": "FAILED",
            "messages": [ai(say(f"The order failed ({why}). Apologise to the user.", state))]}


# ---- edges ----

def after_take(state: State):
    return {"CONFIRMED": "cook", "UNRELATED": "order_failed", "AWAITING_ORDER": END}.get(state["status"], "order_confirm")


def after_confirm(state: State):
    return "cook" if state["status"] == "CONFIRMED" else "order_failed"


def after_cook(state: State):
    if state["status"] == "READY":
        return "serve"
    return "cook" if state["cook_retries"] > 0 else "apologize"


def after_serve(state: State):
    return {"COMPLETE": END, "RECOOK": "cook"}.get(state["status"], "apologize")


g = StateGraph(State)
for name, fn in [("take_order", take_order), ("order_confirm", order_confirm), ("order_failed", order_failed),
                 ("cook", cook), ("serve", serve), ("apologize", apologize)]:
    g.add_node(name, fn)
g.add_edge(START, "take_order")
g.add_conditional_edges("take_order", after_take, ["cook", "order_failed", "order_confirm", END])
g.add_conditional_edges("order_confirm", after_confirm, ["cook", "order_failed"])
g.add_edge("order_failed", END)
g.add_conditional_edges("cook", after_cook, ["serve", "cook", "apologize"])
g.add_conditional_edges("serve", after_serve, ["cook", "apologize", END])
g.add_edge("apologize", END)
graph = g.compile()


def turn(state: dict, text: str) -> dict:
    """Run one user turn. `state` is the previous result (or {} to start)."""
    return graph.invoke({**INITIAL, **state, "messages": [*state.get("messages", []), {"role": "user", "content": text}]})


if __name__ == "__main__":
    import os
    if os.path.exists(".env"):  # local runs: load GROQ_API_KEY etc. from .env
        for line in open(".env"):
            k, _, v = line.strip().partition("=")
            if k and not k.startswith("#"):
                os.environ.setdefault(k, v.strip().strip('"'))
    print("Menu:", ", ".join(f"{d} ({q})" for d, q in MENU.items()))
    state = {}
    while not state.get("final_result"):
        state = turn(state, input("You: "))
        print("Agent:", state["messages"][-1].content)
    print("FINAL RESULT:", state["final_result"])
