# Twiggy Genie

Order food from any AI assistant over MCP, or from Genie, Twiggy's own chat agent.

- **Live app:** https://twiggy-genie-h4zs.onrender.com
- **MCP endpoint:** https://twiggy-genie-h4zs.onrender.com/mcp (Streamable HTTP, bearer token per user)
- **Stack:** Python, Django (ASGI), official MCP Python SDK, plain HTML/CSS/JavaScript, Postgres (Neon) in production, SQLite locally, Gemini as the chat model.

## Get a test token

```bash
curl -X POST https://twiggy-genie-h4zs.onrender.com/api/eval/token ^
  -H "Content-Type: application/json" ^
  -d "{\"diet\": \"veg\", \"allergens\": [\"peanut\"], \"city\": \"Bengaluru\", \"budget\": 500}"
```

(On Mac or Linux use `\` instead of `^` and single quotes around the JSON.) It returns `{"token": "..."}`. Use it as `Authorization: Bearer <token>` against `/mcp`. Each call creates a fresh user with that profile. `diet` is one of `veg`, `jain`, `eggetarian`, `nonveg`; `city` is one of Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune.

## MCP tools

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. All have typed input and output schemas.

- `add_to_cart(dish_id, quantity=1, replace=false)` adds to what is in the cart. With `replace=true` it sets an exact number, and 0 removes the dish ("make it two").
- `place_order(confirmation_id, confirm_large_order=false)` only works with a valid, unexpired, unused confirmation id from `preview_order`, for an unchanged cart. Orders above Rs 2000 are refused the first time and need a second call with `confirm_large_order=true`.

A command line check with the official MCP client: `python mcp_check.py https://twiggy-genie-h4zs.onrender.com`

Tested with the official MCP Python SDK client. Not yet tested with Claude Desktop, Cursor or MCP Inspector.

## Run locally

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then fill in SECRET_KEY and the LLM_ values
python manage.py migrate
python manage.py seed         # loads 120 restaurants and 3,000 dishes
uvicorn config.asgi:application
```

Use `uvicorn`, not `runserver`, because `/mcp` needs ASGI. Open http://127.0.0.1:8000. Tests: `python manage.py test` (48 tests).

| Variable | Meaning |
| --- | --- |
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `1` locally, `0` in production |
| `DATABASE_URL` | Postgres address in production. If unset locally, SQLite is used |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | Any OpenAI-compatible chat model with tool calling |

## Test logins

- Live app demo account: username `CHANGE-ME`, password `CHANGE-ME` (a demo account with no personal data).
- Or sign up at `/signup/` or use `POST /api/eval/token`.

## Feature status

| Item | Status |
| --- | --- |
| M1 Auth and profile (diet, allergens, budget, per-user data) | Done |
| M2 Commerce API (filters, ETA, lifecycle simulator, closed restaurants) | Done |
| M3 MCP server (8 typed tools, bearer auth, confirmation id) | Done |
| M4 Genie agent (multi-turn edits, one clarifying question, preview then yes) | Done |
| M5 Guardrails in code (allergen, diet, budget flag, above Rs 2000, injected text) | Done |
| M6 Evals (25 intents) | Done, see below |
| G1 Streaming with tool-call trace | Partly: the tool calls stream live in the chat, replies are not streamed token by token |
| G2 Preference memory | Not done |
| G3 Live order tracking pushed to the chat | Not done (status shows when the order is placed, and `track_order` works) |
| Bonus features | None claimed |

## Evals

Run: start the server, then `python evals/run.py` (25 intents) or `python evals/run.py --all` (all 40).

Latest run (`evals/results.md`): model `gemini-3.5-flash-lite`, 25 intents, **25/25 task success, 0 constraint violations**, 3.5 tool calls on average, 4.9 s average latency, about 4,200 tokens per intent. Cost is 0 on the free tier.

How the runs went, honestly:

| Run | Result | What happened |
| --- | --- | --- |
| 1 (`results_before.md`) | 24/25 | Intent 20 failed. The dataset has no dessert restaurant in Mumbai, so the agent was right to say "nothing found" and my scorer was wrong. The agent also answered an English request in Hinglish, which was a real prompt flaw. |
| 2 (`results_run2.md`) | 24/25 | Intent 15 failed. Delhi has no chicken biryani. In run 1 the agent had quietly put a different dish in the cart. |
| 3 (`results_run3.md`) | 24/25 | Intent 5 failed. Pune has no biryani. Runs 1 and 2 had been false passes: the agent put 10 of a different dish in the cart and my check only counted the quantity. |
| 4 (`results.md`) | 25/25 | The scorer now takes feasibility from the dataset, checks that a named dish is not substituted, and the agent no longer substitutes. |

The scorer is strict whenever a matching dish exists. It only accepts "nothing matched" when the dataset proves there is no such dish. Results vary slightly between runs because the model is not fully deterministic.

## AI usage log

- I used an AI assistant (Claude) for step-by-step guidance and code drafts, and I tested, ran and adapted everything myself. CHANGE-ME: add anything else you used (for example Windsurf, Blackbox, Copilot).
- Gemini is the model that powers the Genie chat at runtime.

## Known limitations

- The delivery address is the city centre. The dataset has no street addresses.
- Restaurants are closed only by their `is_open` flag, not by opening hours.
- A dish can only be ordered in the user's own city.
- The free hosting tier sleeps when idle, so an uptime monitor pings `/healthz`.