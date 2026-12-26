# How well does it work?

Made from `results/held_back_3.json` by `uv run -m evals.report`.

40 new questions were asked 3 times with each of three designs: 30
that the rules answer, and 10 that they don't. The designs were fixed before any
of these questions were used.

Scored on December 26, 2026 with `gemini-3.5-flash-lite`, at commit `2073197`.

| Design | Right answers | Each run | Cited | Refused | Time |
|---|---|---|---|---|---|
| **Search** (what the page uses now) | **69 of 90** (77%) | 24, 23, 22 of 30 | 80 of 90 | 30 of 30 | about 7 s |
| **Search, then all the rules** if no answer is found | **79 of 90** (88%) | 27, 26, 26 of 30 | 90 of 90 | 30 of 30 | about 7 s |
| **All the rules** in one prompt, with no search | **82 of 90** (91%) | 28, 28, 26 of 30 | 90 of 90 | 30 of 30 | about 5 s |

- **Right:** the direct answer is correct, nothing in it is false, and it doesn't leave
  out a condition that changes the answer or a step that the passenger must take.
- **Cited:** it cites a section that answers the question. This is easier to pass.
- **Refused:** it says that the rules don't cover a question that they don't cover.
- **Time** is rough: the typical time of each step, added up, on a busy laptop. A retry
  adds about 5 seconds.

## What went wrong

| Design | Right | Incomplete | Wrong | No answer |
|---|---|---|---|---|
| **Search** (what the page uses now) | 69 | 5 | 6 | 10 |
| **Search, then all the rules** if no answer is found | 79 | 5 | 6 | 0 |
| **All the rules** in one prompt, with no search | 82 | 5 | 3 | 0 |

Every question that any design missed, with right answers out of 3:

| Question | Search | Retry | All | What went wrong |
|---|---|---|---|---|
| Q108. Is there a deadline for making a claim against the airline, and who can tell me what it is? | 0 | 3 | 3 | The search missed the rule, so it said "not covered". |
| Q114. I paid extra for a window seat, but they changed planes and put me in the middle. Do I get that charge back? | 0 | 0 | 0 | Doesn't say that the passenger must report it if only some passengers were affected (§ 260.4). Says no request is needed. If only some passengers were affected, they must report it (§ 260.4). |
| Q120. I have arthritis and need an aisle seat, but this airline lets people sit anywhere. How do I make sure I get one? | 0 | 3 | 3 | The search missed the rule, so it said "not covered". |
| Q121. They stopped me flying because I was contagious. Can I use my ticket later without paying more? | 2 | 3 | 3 | The search missed the rule, so it said "not covered". |
| Q123. I'm blind. Will I be able to use the self check-in machines at the airport? | 0 | 0 | 2 | Says or implies that every machine is accessible. Only 25% in each location must be (§ 382.57). Says every machine installed since December 2016 must be accessible. That stops once 25% are (§ 382.57). |
| Q125. I can't bend my leg, and I only asked for a seat with extra room on the morning of my flight. Do they have to move somebody for me? | 0 | 0 | 0 | Leaves out airlines that block seats, where the deadline is 24 hours before departure (§ 382.83). Says no outright. With priority seats, the airline must move someone if the passenger checked in an hour early (§ 382.83). |
| Q126. My father can't feed himself. Will the cabin crew do it for him? | 1 | 1 | 2 | Says he must travel with an attendant. The rules don't require one. Says the crew will not feed him. The rule only says that they don't have to (§ 382.113). |
| Q127. How do I report an airline to the government for breaking the disability rules? | 0 | 3 | 3 | The search missed the rule, so it said "not covered". |

## How far to trust this

- **The set is small.** The 30 questions were each asked 3 times, so the
  answers aren't 90 separate tests. A gap of one or two questions means little.
- **Claude wrote the questions and graded the answers.** The project's owner approved
  the questions and their right answers first. The grading hid which design wrote each
  answer, but nobody else has checked it. Every grade is in `results/`.
- **All three designs read the same hand-written notes** on seven rules that the model
  used to misread.
- **These questions are now used up.** Another change needs new ones.

## Run it

| Command | What it does |
|---|---|
| `uv run -m evals.search --rephrase` | Scores the search on the tuning questions |
| `uv run -m evals.answers --design retry` | Scores a design's citations and refusals |
| `uv run -m evals.answers --save FILE` | Also saves the answers, ready to be graded |
| `uv run -m evals.report` | Rebuilds this page from the graded answers |

`questions.json` holds every question, with the sentence that proves its answer. The
[readable version](../docs/QUESTIONS.md) is easier to review. Earlier results, and what
was tried, are in [docs/RESULTS.md](../docs/RESULTS.md).
