import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import MENU, turn  # noqa: E402

app = FastAPI()


class Turn(BaseModel):
    state: dict = {}
    text: str


@app.post("/api/chat")
def chat(t: Turn):
    # shortcut: the client holds the state (serverless has no memory), so a user could edit
    # their own retry counters; move state to a DB/checkpointer before real use.
    s = turn(t.state, t.text[:500])
    s["messages"] = [{"role": "user" if m.type == "human" else "assistant", "content": m.content} for m in s["messages"]]
    return s


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Restaurant Order Agent</title><style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem}
#log{border:1px solid #ccc;border-radius:8px;padding:1rem;min-height:300px}
.user{text-align:right;color:#1a4fb8}.assistant{color:#222}p{margin:.5rem 0}
form{display:flex;gap:.5rem;margin-top:1rem}input{flex:1;padding:.5rem}small{color:#666}
</style></head><body><h1>Restaurant Order Agent</h1><p><small>Menu (stock): MENU</small></p>
<div id="log" aria-live="polite"></div><form id="f"><label for="t" hidden>Message</label>
<input id="t" placeholder="e.g. 2 pizzas" autocomplete="off"><button>Send</button></form>
<p><small id="st"></small></p><script>
let state={};const log=document.getElementById('log'),t=document.getElementById('t'),st=document.getElementById('st');
function add(r,c){const p=document.createElement('p');p.className=r;p.textContent=c;log.append(p)}
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const text=t.value.trim();if(!text||state.final_result)return;
t.value='';add('user',text);const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({state,text})});
if(!r.ok){add('assistant','Error: '+r.status);return}state=await r.json();add('assistant',state.messages.at(-1).content);
st.textContent=`status=${state.status} | order retries=${state.order_retries} cook=${state.cook_retries} serve=${state.serve_retries}`+(state.final_result?` | FINAL: ${state.final_result}`:'')}
</script></body></html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("MENU", ", ".join(f"{d} ({q})" for d, q in MENU.items()))
