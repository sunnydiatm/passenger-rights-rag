# Plan: the passenger rights assistant

Ask a question about a flight in plain English. The assistant answers from the US Department of Transportation's rules, cites the exact section, and says so when the rules don't cover it.

The project has to show two things in an interview: a working demo, and evidence of how well the search works.

## The source

Title 14 of the Code of Federal Regulations, from the official eCFR site. One dated copy is saved in the project, so results can be repeated.

| Part | Covers | Sections | Words |
|---|---|---|---|
| 250 | Overbooked flights | 12 | 4,887 |
| 253 | Contract of carriage | 10 | 1,283 |
| 254 | Baggage liability | 6 | 478 |
| 259 | Tarmac delays and customer service | 9 | 3,999 |
| 260 | Refunds | 11 | 4,100 |
| 382 | Passengers with disabilities | 76 | 31,008 |
| | **Total** | **124** | **45,755** |

## How it works

```
question -> keyword search + meaning search -> combine -> rerank -> model -> answer with citations
```

## Choices to review

1. **Split by section, then by paragraph when a section is long.** The longest section has about 1,900 words. Every piece keeps its section number, so citations are exact.
2. **Search runs on this computer.** Small open models handle meaning search and reranking (`BAAI/bge-small-en-v1.5` and `ms-marco-MiniLM-L-6-v2`). They cost nothing and work without an account.
3. **No vector database.** A few hundred pieces fit in memory, and a plain array searches them instantly. A database would earn its place with far more text.
4. **No RAG framework.** The pipeline is short, and you can explain every line of it.
5. **Rephrasing and answers use a language model**, set by `MODEL` as `provider:name`. It can be on Gemini or OpenRouter, or on this computer with Ollama for no cost.
6. **Definitions follow the rules that use them.** When a passage uses a term that its part of the rules defines, the definition is added for the model to read. This helped the stronger model and hurt the small local one, as `docs/RESULTS.md` shows.

## Phase 1: The rules

**Builds:** the saved copy of the rules, and the code that splits it into pieces.

**Why first:** search can't be better than the text it searches.

- [x] All 124 sections are loaded, and the counts for each part match the table above
- [x] Every piece has a section number, a title and a link to its official page
- [x] A test confirms that joining a section's pieces gives back its full text
- [x] Tests and lint pass

## Phase 2: The test questions

**Builds:** 40 questions, 32 that the rules answer and 8 that they don't.

**Why before the search:** writing the questions first stops them from being shaped to suit it.

- [x] Each answerable question names the section or sections that answer it, with the sentence that proves it
- [x] Questions use a passenger's words, not the wording of the rules
- [x] Every part of the rules has at least one question
- [x] Half are for tuning. The other half are held back and scored once, at the end
- [x] **You have reviewed the questions.** I draft them, and you should be able to defend each one

## Phase 3: Search, and how good it is

**Builds:** keyword search, meaning search, both combined, and reranking, each scored on the same questions.

**Why:** this comparison is the centerpiece of the project.

- [x] One command prints a table of all four approaches: how often the right section is in the top 5, how high it ranks, and the time per question
- [x] The table is reported as it comes out, even if a simpler approach wins
- [x] Questions that every approach misses are listed, with a reason for each
- [x] Tests and lint pass

## Phase 4: Answers with citations

**Builds:** the written answers, and the refusal when the rules don't cover a question.

**Needs:** a language model, on Gemini, on OpenRouter or on this computer with Ollama.

- [x] Rewriting the question in the rules' wording before the search is scored on the tuning questions, and kept only if it clearly helps
- [x] Every answer cites at least one section, and code rejects a citation to a section the search didn't find
- [x] With a stub model, tests cover an answer, a refusal and a made-up citation
- [x] With a real model, the 20 tuning questions are scored on correct citations and on refusing the 4 that have no answer. The held-back 20 are scored once, in phase 5
- [x] Every tuning answer is read against the rules, and none tells the passenger something false. Q08 did until a note was added. Five are still incomplete or unclear, as `docs/RESULTS.md` lists

## Phase 5: The demo

**Builds:** a simple web page and the README.

- [x] The page shows the question, the answer, its citations and the passages behind it
- [x] One command starts it: `uv run -m passenger_rights.web`
- [ ] The README explains the problem, the design, the results table and the limits in under two minutes of reading
- [x] The final held-back questions are scored and reported

## Known limits

- **The rules would fit in one large prompt.** At 46,000 words, search isn't strictly necessary here. It cuts the text sent with each question, shows its sources and would still work on a much larger collection. Expect this question in an interview.
- **The test set is small.** On the 16 held-back answerable questions, one question moves a score by about 6 points, so small differences mean little.
- **US rules only, on one date.** They don't cover other countries, airlines' own promises or later changes.
- **This is not legal advice.** The page will say so.

## Working notes

- Python with uv, in its own git repository. Each phase ends with a commit.
- Work happens on a feature branch, such as `feature/search`. Nothing is pushed straight to `main`: a branch is merged through a pull request once it works and you have approved it.
- The first run of phase 3 downloads the two search models.
- Phase 4 needs `GEMINI_API_KEY` or `OPENROUTER_API_KEY`, unless it uses Ollama, in this project's own `.env`, which git will ignore.
