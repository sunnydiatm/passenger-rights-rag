# Passenger rights assistant

Ask a question about a flight in plain English. The assistant answers from the US Department of Transportation's rules, cites the exact section, and says so when the rules don't cover it.

> **Q:** They moved me from business to economy. Can I cancel and get everything back?
>
> **A:** Yes, you can cancel your flight and receive a full refund of your airfare, including taxes and ancillary fees, because being downgraded to a lower class of service qualifies as a significant change. […] *(§ 260.2, § 260.6)*

This is not legal advice.

## The problem

Passengers say "bumped" and "suitcase". The rules say "denied boarding" and "baggage", across 124 sections and about 46,000 words. A wrong answer can cost someone money, so every answer has to show its source.

## How it works

1. A language model rewrites the question three ways in the rules' wording.
2. Keyword and meaning search run on every version. A reranker scores each passage against all of them and keeps the best five.
3. Definitions of the terms those passages use are added, and sentences cut short are finished.
4. The model answers from those passages only, or says the rules don't cover the question.
5. Code rejects any answer that cites a section the model wasn't given.

Search runs on your computer. There is no vector database or RAG framework, because 251 passages fit in memory.

## Results

The latest test asked 40 new questions three times with each of three designs, and graded every answer:

| Design | Right answers | Refuses what isn't covered |
|---|---|---|
| Search (what the page uses now) | 69 of 90 (77%) | 30 of 30 |
| Search, then all the rules if no answer is found | 79 of 90 (88%) | 30 of 30 |
| All the rules in one prompt, with no search | **82 of 90 (91%)** | 30 of 30 |

**Most of the gap comes from the search missing a rule.** [evals/README.md](evals/README.md) has every question that went wrong, why, and how far to trust the scores.

### Earlier results

Held-back questions are scored once, after the design is fixed. The first two sets measured citations, both with `gemini-3.5-flash-lite`:

| Check | First set, earlier search | Second set, current search |
|---|---|---|
| Cites the right sections | 13 of 16 | **21 of 24** |
| Refuses what isn't covered | 4 of 4 | **5 of 6** |

**The sets have different questions, so this doesn't show that the search improved.** Where both searches could be compared, on 21 questions from the second set, each found the right rule for 18.

Rewriting the question is what helped the search most. On the first 16 tuning questions, it found the proof in the top five for:

| Search | Proof found |
|---|---|
| Keyword | 7 of 16 |
| Meaning | 10 of 16 |
| Combined and reranked | 12 of 16 |
| **With the question rewritten once** | **14.5 of 16**, the average of four runs |

[docs/RESULTS.md](docs/RESULTS.md) has every experiment, including the ones that didn't help.

## Limits

- **Some answers are wrong.** In the second set, all 21 cited answers matched the rules. But one told a passenger that a spoken disability complaint needs no written reply, when the rules require one.
- **"Not covered" can be wrong.** It can mean that the search missed the rule, which happened in 10 of 90 answers in the latest test. The rewording varies, so the same question can get a different result.
- **The test sets are small.** One question moves a score by 4 to 6 points, and each held-back score is a single run.
- **At this size, search isn't the most accurate choice.** Putting all the rules in one prompt did best. But it sends about 58,000 tokens with each question, and Gemini's free tier allows only about four of those a minute.
- **Only six parts of the regulations are included.** "Not covered" means that these parts don't cover the question, not that no US rule does.
- **US rules only, as of December 18, 2026.** Other countries' rules, airlines' own promises and later changes aren't covered.

## Run it

You need [uv](https://docs.astral.sh/uv/) and either a free [Gemini API key](https://aistudio.google.com/apikey) or [Ollama](https://ollama.com).

```
cp .env.example .env
uv run -m passenger_rights.web
```

Before starting, choose a model in `.env`:

- **Gemini:** set `MODEL=gemini:gemini-3.5-flash-lite` and `GEMINI_API_KEY`. Google uses free-tier questions to improve its products, so leave out personal details.
- **Ollama:** run `ollama pull gemma4:e2b` and keep the default. Questions stay on your computer.

Then open http://localhost:8020. The first start downloads about 500 MB of search models.

`uv run pytest` runs the tests, which never call a real model.
