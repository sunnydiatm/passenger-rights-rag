# Passenger rights RAG

Answers questions about US air passenger rights from the Department of Transportation's rules, with citations. It's an interview project, so measured quality and honest limits matter more than features.

Read `docs/PLAN.md` for the phases and what is still open, and `docs/RESULTS.md` for the scores and what was tried.

## Rules

- Claude writes and runs the code. The user reviews it, so don't ask them to copy or paste code.
- Never push to `main`. Work on a feature branch, and open a pull request once the work functions. The user approves every merge.
- Commit with this repo's Git identity, which uses a GitHub noreply address. Never put a personal email address in a commit.
- Never commit `.env` or show the API key.
- Don't score or tune on the held-back questions. Each set is scored once, with `--split`. `held_back`, `held_back_2` and `held_back_3` have all been scored, so another change needs new questions.
- Don't edit `docs/QUESTIONS.md` by hand. `evals/questions.py` generates it from `evals/questions.json`. `evals/report.py` generates `evals/README.md` from the graded answers in `evals/results`.
- Tests never call a real model.
- A right citation isn't a right answer. Read the answers against the rules before calling a model good enough.
- Don't put wording from the test questions in a prompt. It inflates the scores.

## Commands

| Command | What it does |
|---|---|
| `uv run -m passenger_rights.web` | Starts the web page at http://localhost:8020 |
| `uv run -m passenger_rights.ask "question"` | Answers one question |
| `uv run -m evals.search --rephrase` | Scores the search on the tuning questions |
| `uv run -m evals.answers` | Scores the answers on the first 20 tuning questions. Add `--split tuning_2` for the other 30, and `--design all` or `--design retry` for the other designs |
| `uv run -m evals.report` | Rebuilds the results page from the graded answers |
| `uv run pytest` | Runs the tests |
| `uv run ruff check && uv run ruff format --check` | Checks the code |

## The model

`MODEL` in `.env` chooses it, as `provider:name`. `.env.example` shows each provider: `gemini` (needs `GEMINI_API_KEY`), `openrouter` (needs `OPENROUTER_API_KEY`) and `ollama` (needs Ollama running).

- To try another model for one run, put it in front of the command: `MODEL=ollama:gemma4:e2b uv run -m evals.answers`.
- Without `MODEL`, the default is `ollama:gemma4:e2b`.
- Don't use `gemini-3.5-flash`: Google sends its requests to 3.6, so the scores would carry the wrong name.
- Google uses free-tier Gemini content to improve its products, so don't send personal details.
- Scoring waits and tries again when a model is busy. The web page retries twice, within about 6 seconds, and only when the model is overloaded. `ask` doesn't retry.
- OpenRouter's free models allow about 50 requests a day, and scoring the tuning answers takes about 40.
- Replies are saved in `.cache/replies` for each model and prompt, so an interrupted scoring run carries on where it stopped. A rerun repeats saved replies, so it doesn't show how much a model varies.

## Where things stand (December 26, 2026)

- All five phases are merged into `main`. Start new work on a new branch from `main`.
- `main` needs a pull request with a review from the code owner, the user, as `.github/CODEOWNERS` says. They can't approve a pull request opened from their own account, so merging one takes the admin override. Never use it unless the user asks for it on that pull request.
- Tuning answers with the current search: 40 of 40 citations and 10 of 10 refusals, over `tuning` and `tuning_2`. The rewordings were the saved ones used to choose the search, so don't quote this as a fair test.
- Seven notes in `NOTES` in `rules.py`, which only the model sees, fixed Q08, Q13, Q15, Q46, Q54 and Q60. General prompt changes didn't work, or caused mistakes in other answers that the score didn't show.
- After changing a note, read every changed answer. A note's instructions can leak into an answer.
- The notes were written from the tuning questions, so a fair score of the answers needs new questions.
- The user chose `gemini:gemini-3.5-flash-lite`, not `gemini-3.8-flash`.
- First held-back set: 13 of 16 citations and 4 of 4 refusals. Second set, with the search that uses three rewordings: 21 of 24 and 5 of 6.
- On the second set, the new search was not shown to beat the old one: 18 each on the 21 questions that could be compared.
- Third held-back set, three runs, right answers of 90: 69 for the search, 79 for the search with a retry on all the rules, 82 for all the rules in one prompt. All refused 30 of 30. The page still uses the search, until the user chooses.
- Gemini's free tier allows 15 requests a minute, 500 a day and 250,000 input tokens a minute for Flash-Lite. One prompt with all the rules is about 58,000 tokens, so only four fit in a minute.
