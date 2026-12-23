# Passenger rights RAG

Answers questions about US air passenger rights from the Department of Transportation's rules, with citations. It's an interview project, so measured quality and honest limits matter more than features.

Read `docs/PLAN.md` for the phases and what is still open, and `docs/RESULTS.md` for the scores and what was tried.

## Rules

- Claude writes and runs the code. The user reviews it, so don't ask them to copy or paste code.
- Never push to `main`. Work on a feature branch, and open a pull request once the work functions. The user approves every merge.
- Commit with this repo's Git identity, which uses a GitHub noreply address. Never put a personal email address in a commit.
- Never commit `.env` or show the API key.
- Don't score or tune on the held-back questions. They are scored once, at the end of phase 5, with `--held-back`.
- Don't edit `docs/QUESTIONS.md` by hand. `passenger_rights/questions.py` generates it from `data/questions.json`.
- Tests never call a real model.
- A right citation isn't a right answer. Read the answers against the rules before calling a model good enough.
- Don't put wording from the test questions in a prompt. It inflates the scores.

## Commands

| Command | What it does |
|---|---|
| `uv run -m passenger_rights.web` | Starts the web page at http://localhost:8020 |
| `uv run -m passenger_rights.ask "question"` | Answers one question |
| `uv run -m passenger_rights.evaluate --rephrase` | Scores the search on the tuning questions |
| `uv run -m passenger_rights.evaluate_answers` | Scores the answers on the tuning questions |
| `uv run pytest` | Runs the tests |
| `uv run ruff check && uv run ruff format --check` | Checks the code |

## The model

`MODEL` in `.env` chooses it, as `provider:name`. `.env.example` shows each provider: `gemini` (needs `GEMINI_API_KEY`), `openrouter` (needs `OPENROUTER_API_KEY`) and `ollama` (needs Ollama running).

- To try another model for one run, put it in front of the command: `MODEL=ollama:gemma4:e2b uv run -m passenger_rights.evaluate_answers`.
- Without `MODEL`, the default is `ollama:gemma4:e2b`.
- Don't use `gemini-3.5-flash`: Google sends its requests to 3.6, so the scores would carry the wrong name.
- Google uses free-tier Gemini content to improve its products, so don't send personal details.
- Scoring waits and tries again when a model is busy. The web page retries twice, within about 6 seconds, and only when the model is overloaded. `ask` doesn't retry.
- OpenRouter's free models allow about 50 requests a day, and scoring the tuning answers takes about 40.
- Replies are saved in `.cache/replies` for each model and prompt, so an interrupted scoring run carries on where it stopped. A rerun repeats saved replies, so it doesn't show how much a model varies.

## Where things stand (December 23, 2026)

- `main` has phases 1 to 3. `feature/answers` has phase 4, and `feature/web` builds on it with the web page. Neither has a pull request yet.
- `gemini:gemini-3.5-flash-lite` is the best model so far: 16 of 16 citations and 4 of 4 refusals on the tuning questions. It answers with medium reasoning, which fixed Q11. Q10 now wrongly says the passenger must explicitly reject a credit, so phase 4 isn't ready to merge.
- The added definitions helped Flash-Lite but made the local `gemma4:e2b` worse.
- `README.md` is drafted. Its results need the held-back scores before it is finished.
- The user chose to continue with Flash-Lite only, not `gemini-3.8-flash`.
- Next: fix Q10 and read every answer again. Then score the held-back questions once, and open the pull requests, answers first.
