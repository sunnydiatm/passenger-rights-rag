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
3. Definitions of the terms those passages use are added, and sentences cut short are finished.
4. The model answers from those passages only, or says the rules don't cover the question.
5. Code rejects any answer that cites a section the model wasn't given.

Search runs on your computer. There is no vector database or RAG framework, because 251 passages fit in memory.

## Results

The final test used 20 held-back questions, scored once with `gemini-3.5-flash-lite` after the design was fixed. The tuning questions were used to improve the design.

| Check | Held back | Tuning, three runs |
|---|---|---|
| Cites the right sections | **13 of 16** | 14 to 16 of 16 |
| Refuses what isn't covered | **4 of 4** | 4 of 4 |

All three misses came from the search. The model never saw the right rule, so it said "not covered" rather than guess.

Rewriting the question helped the search most. On the tuning questions, it found the proof in the top five for:

| Search | Proof found |
|---|---|
| Keyword | 7 of 16 |
| Meaning | 10 of 16 |
| Combined and reranked | 12 of 16 |
| **With the question rewritten** | **15 of 16** |

[docs/RESULTS.md](docs/RESULTS.md) has every experiment, including the ones that didn't help.

## Limits

- **A right citation isn't always a right answer.** Read against the rules, 12 of the 13 cited held-back answers were right. One promised a bag fee refund without saying that you must file a baggage report first.
- **"Not covered" can be wrong.** It can mean that the search missed the rule. The rewording varies, so the same question can get a different result.
- **The test set is small.** One question moves a score by about 6 points, and the held-back score is a single run.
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
