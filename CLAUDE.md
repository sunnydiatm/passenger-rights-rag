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

`MODEL_NAME` and `MODEL_URL` in `.env` choose it. Without `MODEL_URL`, requests go to OpenRouter with `OPENROUTER_API_KEY`. `.env.example` shows both setups.

- The local default is `gemma4:e2b`, and Ollama must be running.
- To try another model for one run, set the variables in front of the command. An empty `MODEL_URL=` selects OpenRouter.
- OpenRouter's free models allow about 50 requests a day, and scoring the tuning answers takes about 40.
- Replies are saved in `.cache/replies` for each model and prompt, so an interrupted scoring run carries on where it stopped. A rerun repeats saved replies, so it doesn't show how much a model varies.

## Where things stand (December 22, 2026)

- `main` has phases 1 to 3. `feature/answers` has phase 4, and `feature/web` builds on it with the web page. Neither has a pull request yet.
- The local model still tells passengers some false things, so phase 4 isn't ready to merge.
- Next: score one named, larger free model on OpenRouter on the tuning questions and read every answer. Then write the README, score the held-back questions once, and open the pull requests, answers first.
