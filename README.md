# Passenger rights assistant

Ask a question about a flight in plain English. The assistant answers from the US Department of Transportation's rules, cites the exact section, and says so when the rules don't cover it.

> **Q:** They moved me from business to economy. Can I cancel and get everything back?
>
> **A:** Yes, you can cancel your flight and receive a full refund of your airfare, including taxes and ancillary fees, because being downgraded to a lower class of service qualifies as a significant change. […] *(§ 260.2, § 260.6)*

This is not legal advice.

## The problem

Passengers say "bumped" and "suitcase". The rules say "denied boarding" and "baggage", across 124 sections and about 46,000 words. A wrong answer can cost someone money, so every answer has to show its source.

## How it works

1. A language model rewrites the question in the rules' wording.
2. Keyword and meaning search run on both versions, and a reranker picks the best five passages.
3. Definitions of the terms those passages use are added.
4. The model answers from those passages only, or says the rules don't cover the question.
5. Code rejects any answer that cites a section the model wasn't given.

Search runs on your computer. There is no vector database or RAG framework, because 251 passages fit in memory.

## Results

On the 20 tuning questions, which were used to improve the design:

| Search | Finds the proof in the top 5 |
|---|---|
| Keyword | 7 of 16 |
| Meaning | 10 of 16 |
| Combined and reranked | 12 of 16 |
| **With the question rewritten** | **15 of 16** |

| Answers | Cites the right sections | Refuses what isn't covered |
|---|---|---|
| `gemma4:e2b`, on a laptop | 13 of 16 | 3 of 4 |
| **`gemini-3.5-flash-lite`** | **16 of 16** | **4 of 4** |

The rewritten search and the Gemini answers both use `gemini-3.5-flash-lite`. Another 20 held-back questions **have not been scored yet**. They will be scored once, at the end, as the fair test.

[docs/RESULTS.md](docs/RESULTS.md) has every experiment, including the ones that didn't help.

## Limits

- **A right citation isn't always a right answer.** Read against the rules, one of the 16 Gemini answers still misstates a rule, and a few have smaller wording problems.
- **The test set is small.** One question moves a score by about 6 points, and each answer score is a single run.
- **The rules would fit in one large prompt.** Search sends less text and shows its sources, but it isn't strictly necessary at this size.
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
