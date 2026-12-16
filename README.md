# Restaurant Order Agent (LangGraph + Claude)

A LangGraph agent that takes a one-dish food order, checks the menu, cooks and serves it with retry limits.

**Graph:** `take_order` → `order_confirm` → `cook` → `serve` → END, with `order_failed` and `apologize` branches.
- Order attempts: 3 (unrelated messages, partial and unavailable orders each use one)
- Cook attempts: 2 (a cook failure or a re-cook after a failed serve uses one)
- Serve attempts: 2
- Cook / serve fail with 40% probability.

## Run
```
pip install -r requirements.txt
set ANTHROPIC_API_KEY=...        # or: ant auth login
python agent.py                  # CLI chat
python test_agent.py             # TC1-TC3 simulations, no API calls
```

## Web / Vercel
`api/index.py` is a FastAPI app with a small chat page. Deploy with `vercel` and set `ANTHROPIC_API_KEY` in the project's environment variables.
