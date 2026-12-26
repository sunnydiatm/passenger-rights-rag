# Search results

From `uv run -m evals.search`, on the 16 answerable tuning questions. The held-back questions were scored once, at the end. See [the first held-back result](#the-first-held-back-result), and [the second](#the-second-held-back-result) for the current search.

| Approach | Right section | Proof | Rank score | Time per question |
|---|---|---|---|---|
| Keyword | 7 of 16 | 7 of 16 | 0.35 | 0 ms |
| Meaning | 10 of 16 | 10 of 16 | 0.56 | 4 ms |
| Combined | 11 of 16 | 10 of 16 | 0.52 | 5 ms |
| Combined and reranked | 13 of 16 | 12 of 16 | 0.62 | 741 ms |

- **Right section:** a piece of the right section is in the top 5 pieces.
- **Proof:** the piece holding the sentence that answers the question is in the top 5. This is the stricter test, because the model can only use what it is given.
- **Rank score:** 1.00 means the proof is always first, 0.50 is like always being second.
- A question that needs two sections counts only if both are found.

## What this shows

- **Keyword search does worst.** Passengers say "bumped" and "suitcase". The rules say "denied boarding" and "baggage".
- **Combining didn't beat meaning search alone.** It found the same number of proofs and ranked them slightly lower, because the keyword half pulls good results down.
- **Reranking helps most, and costs the most time.** It rereads 20 pieces for every question.
- **The set is small.** One question is about 6 points, so 12 against 10 is encouraging, not proof.

## Questions every approach missed

| Question | Why |
|---|---|
| Q03, booked with miles | The rules say "zero fare ticket", which shares no words with the question. The proof was 24th after combining, just outside the 20 that get reranked. |
| Q06, lost suitcase cap | The proof is in a short section that never says "suitcase" or "lost". Meaning search had it 10th, and the keyword half pushed it down. Reranking brought it up to 9th. |
| Q13, moved to economy | It needs two sections. The refund rule was found first by meaning search, but the downgrade is one line in a long list of definitions, so its piece is about many things at once. |
| Q15, broken wheelchair | Meaning search had it 10th. Combining pushed it to 39th, so the reranker never saw it. Section 382.130, on mishandled wheelchairs, took the top places. |

## What was tried to improve it

The first idea was that Q06 and Q15 failed because combining hid good meaning results from the reranker. That was wrong. Given those results directly, the reranker still left both proofs out of the top 5.

Each row changes one thing from the design above. All scores are on the tuning questions.

| Change | Proof in the top 5 |
|---|---|
| **The design above** | **12 of 16** |
| Rerank the best 20 meaning results | 12 of 16 |
| Rerank the best 10 of each search | 12 of 16 |
| Rerank the best 20 of each search | 12 of 16 |
| Smaller pieces, up to 120 words | 13 of 16 |
| Smaller pieces, with each of the three changes above | 12 of 16 each |
| A larger meaning model, `bge-base-en-v1.5` | 12 of 16 |
| A different reranker, `jina-reranker-v1-turbo-en` | 11 of 16 |

The design stays as it was. Smaller pieces found one more proof but had a lower rank score, 0.60 against 0.62, and picking the best of ten tries on 16 questions would mostly be picking luck.

Keeping 10 pieces instead of 5 finds 13 of 16, and meaning search alone matches that without the reranker's wait.

## Rephrasing the question

The remaining misses were mostly about wording: "basically free" against "zero fare ticket". So a language model now puts the question into the rules' wording, and both versions are searched. From `uv run -m evals.search --rephrase`, with `gemma4:e2b` running on a laptop:

| Approach | Proof | Rank score | Time per question |
|---|---|---|---|
| Combined and reranked | 12 of 16 | 0.62 | 318 ms |
| Reranked, question rephrased | 15 of 16 | 0.71 | 716 ms |

**The first result was not trustworthy.** One run scored 15, but the prompt's example, "baggage" for a suitcase, came from a test question. With a neutral example, one run scored 11. So three versions of the prompt were run four times each, with the model's thinking turned off:

| Example in the prompt | Rephrased only, average | Both versions searched, average |
|---|---|---|
| Suitcase | 13.8 | 13.2 |
| Neutral | 13.5 | 13.8 |
| **None** | 14.2 | **14.5** |

All 24 runs beat 12, so rephrasing stays. The gaps between the versions are too small to mean much. The version with no example was chosen because it can't give away an answer.

## Answers

From `uv run -m evals.answers`, on the tuning questions with `gemma4:e2b`:

| Check | Score |
|---|---|
| Cites the right sections | 14 of 16 |
| Refuses what the rules don't cover | 4 of 4 |

Earlier versions of the prompt scored between 11 and 15 on citations, and 3 or 4 on refusals.

**A right citation is not a right answer.** Reading each answer against the rules found problems that the score counts as right:

- Q01 gives the right amount, but quotes the four-hour threshold for international flights. For a domestic flight it is two hours.
- Q08 leaves out the 24-hour deadline.
- Q09 answers the question, then wrongly promises compensation for a late flight. That rule is about overbooking.

These are misreadings by a small model that had the right rule in front of it, so it was compared with a stronger one.

## A stronger model, and adding definitions

`gemini-3.5-flash-lite` was scored on the same questions. It fixed all three problems above, but wrongly said the rules don't cover Q13, a downgrade from business to economy. The search had found the refund rule, but not the definition that counts a downgrade as a significant change.

That definition is one line in a long list, so it ranks badly for any question. Now, when a passage uses a term that its part of the rules defines, the definition is added after the five passages. One-word terms such as "carrier" are left out, because they appear almost everywhere. This adds 30 to 860 words to a question. The search and the prompts did not change.

| Model | Definitions | Right citations | Right refusals |
|---|---|---|---|
| `gemma4:e2b` | no | 14 of 16 | 4 of 4 |
| `gemma4:e2b` | yes | 13 of 16 | 3 of 4 |
| `gemini-3.5-flash-lite` | no | 15 of 16 | 4 of 4 |
| `gemini-3.5-flash-lite` | **yes** | **16 of 16** | **4 of 4** |

- **The proof now reaches the model for all 16 questions,** up from 15 with Flash-Lite's rephrasing. This part doesn't depend on how the model answers.
- **The small model got worse.** With the same searches, it lost Q08, and it answered Q34, about a flight from Paris to Rome, with US overbooking amounts. It had the right rule for Q08 both times, so the extra text seems to distract it.
- **Each score is one run,** and one question is about 6 points. Q13 is also the question that prompted the change, so its gain is expected. The held-back questions are the fair test.

Reading the Flash-Lite answers with definitions against the rules found:

- Q11 gives the right refund, then says the passenger's "obligation to notify" begins when they notice the failure. The rule says the airline's obligation to refund begins once it knows, which can be when the passenger reports it. Without definitions, the answer had a different error: it assumed the wifi was down for everyone.
- Q10 promises a "cash refund". The rule says the original form of payment.
- Q15 says the airline can handle a wheelchair's repair, but not that the passenger can choose their own vendor instead.

The rest match the rules. `gemini-3.8-flash` could not be scored, because every request returned a "high demand" error or timed out.

## Fixing Q11 with more reasoning

Q11 depends on a rule with two cases. If a paid service fails for everyone, the airline's duty to refund begins when it knows. If it fails for one passenger, it begins once that passenger reports it and the airline confirms it. Flash-Lite kept guessing which case applied, or described the airline's duty as the passenger's.

Two fixes were tried, with fresh answers to Q11 each time:

| Prompt | Reasoning | Q11 answers without that mistake |
|---|---|---|
| Unchanged | default | 0 of 2 |
| Told to keep duties with whoever has them | default | 0 of 3 |
| **Unchanged** | **medium** | **3 of 3** |
| Told to keep duties with whoever has them | medium | 3 of 3 |
| Told to keep duties with whoever has them | high | 3 of 3 |

The extra instruction added nothing once the model reasoned more, so the prompt stays as it was. Gemini now answers with medium reasoning. Test answers took about 5 to 11 seconds. Ollama and OpenRouter are unchanged.

All 20 tuning questions were then answered again: **16 of 16 citations and 4 of 4 refusals.** Reading them against the rules found:

- Q11 is right, and explains both cases.
- Q10 no longer says "cash refund", but now says the passenger "must explicitly reject" the credit. That is wrong: under § 260.6, not responding by the scheduled departure date also leads to a refund.
- Q15 now says the airline must pay for repair or replacement, but still not that the passenger can choose the vendor.
- Q01, Q05 and Q09 open with "Yes" though the question isn't a yes or no question. The facts are right.

Answers vary between runs, even at temperature 0, so one clean reading doesn't prove that a mistake is gone.

## Fixing Q10, and asking everything three times

The passage behind Q10 stopped at "(iii) A consumer does not respond to an offer of:", because the section was split there. The rest was in the next piece, ranked sixth. Now a passage that stops mid-sentence is finished from the next piece. This affects 37 of the 251 pieces and typically adds about 50 words.

With `uv run -m evals.answers --runs 3`, every tuning question was then reworded and answered three times:

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Proof given to the model | 16 of 16 | 16 of 16 | 13 of 16 |
| Right citations | 16 of 16 | 16 of 16 | 14 of 16 |
| Right refusals | 4 of 4 | 4 of 4 | 4 of 4 |

- **Q10 is right in all three runs.**
- **The rewording is now the weakest part.** In run 3, Q06 and Q13 were answered "not covered". Their rewordings led the search away from the rule, so the model never saw it.
- Q11 left out the one-passenger case in run 3, and said the airline's duty begins as soon as it knows.
- Q01 says in two runs that payment must be made the same day. § 250.8 allows 24 hours when the replacement flight leaves first.

The design was fixed at this point, and the held-back questions were scored next.

## The first held-back result

Scored once, on December 23, 2026, with `gemini-3.5-flash-lite` at commit `2b3980b`. Nothing was changed in response.

| Check | Tuning, three runs | Held back, one run |
|---|---|---|
| Proof given to the model | 16, 16 and 13 of 16 | **13 of 16** |
| Right citations | 16, 16 and 14 of 16 | **13 of 16** |
| Right refusals | 4, 4 and 4 of 4 | **4 of 4** |

**All three misses came from the search.** The model was not given the right rule, and answered "not covered" instead of making something up. But the rules do cover these questions, so that reply misleads the passenger:

| Question | Rule it needed |
|---|---|
| Q17, told to leave a seat | § 250.7, on removing a passenger who has boarded |
| Q20, where you can sue | § 253.10, on choice-of-forum clauses |
| Q24, a flight landing four hours late | § 260.6 and its definition in § 260.2 |

Reading the other 13 answers against the rules found one with a serious gap. Q25 promises a refund of the bag fee, but leaves out that the passenger must file a Mishandled Baggage Report first (§ 260.5). The other 12 match the rules.

So 12 of the 16 answerable questions got an answer that is both cited and right. The tuning scores were a little optimistic, as expected. The search is the part to improve next, and that needs new test questions, because these have now been seen.

## Improving the search, with new questions

The first held-back questions had been used, so 60 new ones were written and committed (`6820a07`) before any change to the search. Half are for tuning and half are held back, and each half has 24 the rules answer and 6 they don't. The disability rules were drawn at random, and the split was random within each topic. The same author wrote the questions and the search, after seeing the first misses, so they aren't fully independent.

Rewordings often named the wrong part of the rules. So the new prompt asks for three versions with no rule numbers. Ten designs were compared on the 40 answerable tuning questions, old and new, with two sets of rewordings each. The main ones, by how often the proof reached the model:

| Search | Set 1 | Set 2 | Total |
|---|---|---|---|
| One rewording, joined to the question (the old search) | 37 | 36 | 73 of 80 |
| One rewording, scored separately, best variant | 38 | 38 | 76 of 80 |
| Three rewordings, joined | 36 | 33 | 69 of 80 |
| **Three rewordings, scored separately and averaged** | **40** | **38** | **78 of 80** |

## The second held-back result

Scored once, on December 23, 2026, with `gemini-3.5-flash-lite` at commit `fc47d71`. Nothing was changed in response.

| Check | Second held-back set |
|---|---|
| Proof given to the model | 21 of 24 |
| Right citations | **21 of 24** |
| Right refusals | **5 of 6** |

**The new search was not shown to be better.** The old search was run on the same questions, but Gemini's limit of 500 requests a day stopped it after 21 of the 24 rewordings. On those 21, each search gave the model the proof for 18, and each found two that the other missed. The gain on the tuning questions didn't carry over. The new search found the last three, so over all 24 it did at least as well.

The higher score than the first held-back set (13 of 16) can't be credited to the search either, because the questions are different.

Reading the answers against the rules:

- All 21 cited answers match the rules.
- Q72 and Q75 were wrongly answered "not covered", because the search missed the rule.
- **Q91 is wrong.** It says a spoken disability complaint at the airport needs no written reply. § 382.153 requires one from the airline's complaints official.
- **Q96 should have been refused.** Asked about a pet cat, it says that cats can't travel as service animals. That is true, but it reads as a ban on pets, which these rules don't cover.

The same daily limit delayed scoring the tuning answers with the new search. That result is next.

## The tuning answers with the current search

Scored in one run that finished on December 24, 2026, with `gemini-3.5-flash-lite` at commit `e055be3`. Nothing was changed in response.

| Check | First tuning set | Second tuning set | Both |
|---|---|---|---|
| Proof given to the model | 16 of 16 | 24 of 24 | 40 of 40 |
| Right citations | 16 of 16 | 24 of 24 | **40 of 40** |
| Right refusals | 4 of 4 | 6 of 6 | **10 of 10** |

**This is not evidence that the search is perfect.** For the 40 answerable questions, the run reused rewordings saved while the search designs were being compared, and this design was chosen partly because it did best on them. Only the answers were new. The second held-back set, at 21 of 24, is the fairer estimate.

All 50 answers were read against the full text of the rules. The 10 refusals are right. Among the 40 cited answers, one says something the rules don't:

- **Q08 overstates the rule.** It says airlines must let you cancel without penalty for 24 hours. § 259.5 lets the airline choose: allow that, or hold a reservation at the quoted fare without payment. Someone who has already paid may not have the right it promises. The scorer can't see this, because the proof sentence saved with the question leaves out the other option too.

Six more are true as far as they go, but could leave a passenger worse off:

| Question | What is missing or unclear |
|---|---|
| Q13, moved to economy | "You must choose not to fly on the changed flight or accept alternative rebooking" can be read as saying that accepting a rebooking keeps the refund. It loses it. |
| Q15, broken wheelchair | It still doesn't say that the airline must pay for repair or replacement, or that the passenger can choose the vendor (§ 382.130). |
| Q45, undisclosed penalty | The answer is right, but one of its two citations, § 253.8, covers special cases. The general rule for its last sentence is § 253.4. |
| Q46, clothes for a late bag | It says the airline "may" cover them. § 259.5 requires airlines to commit to paying reasonable expenses. |
| Q54, which bag fee | It leaves out that no refund is due until the passenger files a Mishandled Baggage Report (§ 260.5). Q25 had the same gap. |
| Q60, oxygen machine | It leaves out that the airline can ask for a doctor's statement and enough batteries for 150% of the flight, and can deny boarding without them (§ 382.133). |

Q01, Q09 and Q12 still open with "Yes", and Q16 with "No", though none is a yes or no question. The facts in them are right.

## Fixing Q08 with a note

The model had the whole rule in front of it, "held at the quoted fare without payment, or cancelled without penalty", and kept only the second half. Each fix was tried on Q08 with fresh answers. An answer counts if it makes clear that free cancellation is the airline's choice:

| Fix | Right |
|---|---|
| None | 0 of 3 |
| Told to give every option when the airline can choose | 1 of 5 |
| The same idea, worded more strongly, with high reasoning | 0 of 3 |
| Copies out the rule before answering | 0 of 3 |
| Copies out the rule, and the stronger instruction | 2 of 3 |
| Copies out the rule, and lists the airline's choices | 4 of 8 |
| A second request checks the draft against the rule | 0 of 5 |
| **A note beside the rule, saying that the airline chooses** | **6 of 6** |

So the model now reads a short note after that wording, marked as a note. The passages shown to the passenger keep the official text. Three new wordings of the question were also answered correctly.

**This is a hand-written fix for one rule, not a general one.** The note is our reading of § 259.5, and the model may misread other rules that offer a choice. A note must match the wording of the rules exactly, and a test fails if an updated copy changes it.

The note changed what the model read for the questions that find this passage. All 50 tuning questions were scored again: still **40 of 40 citations and 10 of 10 refusals**. Ten answers changed, and all ten were read against the rules. Q08 is right, Q45 now cites only the right section, and none got worse. Q13 is still unclear, and Q15, Q46, Q54 and Q60 did not change.

## Fixing Q13 with a note

The facts in Q13 were right, but the model copied the rule's own phrasing, "chooses not to fly or accept rebooking". That can be read as saying that accepting a rebooking keeps the refund. An answer counts here if it makes clear that accepting any alternative gives the refund up:

| Fix | Clear |
|---|---|
| None | 0 of 4 |
| Told to say what would lose a right | 3 of 5, but those 3 dropped a needed citation |
| Told not to write "if you choose not to do A or B" | 3 of 6 |
| A note that states the consequence | 1 of 5 |
| A note that restates the rule in plain words | 0 of 6 |
| That note, and the instruction above it | 1 of 5 |
| A note that says how to word it, "you must turn down" | 7 of 7, but wrong |
| **A note that says how to word it, "unless you accept"** | **7 of 7** |

"You must turn down" was rejected because § 260.6 also gives a refund to someone who never replies.

All 50 tuning questions were scored again: still **40 of 40 citations and 10 of 10 refusals**. Q10, Q12, Q13 and Q50 changed, and all four match the rules. Three new questions were also answered correctly on the refund: a 40-minute change (no refund), a rebooking already accepted (no refund), and a downgraded passenger who flew anyway (only part of the fare). The last one relied on an overbooking rule, § 250.6, without saying that it covers only oversold flights.

This note goes further than the one for Q08, because it tells the model what to write. That makes this sentence reliable, but it is our wording, not the model's. Q15, Q46, Q54 and Q60 were still incomplete.

## Completing Q15, Q46, Q54 and Q60

**A general fix was tried first, and rejected.** Most of the missing details had reached the model, so the prompt was changed to make it check for steps, papers, payments and choices before answering. It completed the four answers, and all 50 questions still scored 40 of 40 and 10 of 10. But reading them showed new mistakes in answers that had been right:

- Q10 said the passenger "must reject the offered credit". Someone who never replies is owed a refund too.
- Q55 said the refund must be requested first. Some refunds are automatic.
- Q06 said the liability cap "ensures you receive at least this minimum". It is a limit, not a payment.
- Q16 said staff must stay with the passenger, and Q45 added a confusing rule about tickets sold abroad.

The score saw none of this.

**Five more notes were added instead.** They reach only the questions that find those passages:

| Question | What the answer now includes | Tries |
|---|---|---|
| Q15 | The airline must pay for repair or replacement | 6 of 6 |
| Q15 | The passenger can choose the vendor | 5 of 6 |
| Q46 | The airline "must" cover expenses, not "may" | 5 of 5 |
| Q54 | A Mishandled Baggage Report comes first | 5 of 5 |
| Q60 | The doctor's statement, the batteries, and that boarding can be denied | 5 of 5 |

**Notes have their own risk.** An early version of the baggage note leaked into Q53, which told the passenger "When you explain a refund of a bag fee, note that...". Notes that only stated facts didn't leak, but were often ignored. Moving that note to a more specific rule fixed the leak, and no answer in the final run contains a note's instructions.

All 50 were scored again: **40 of 40 citations and 10 of 10 refusals**. Eight answers differ from the run before, and all were read against the rules. No false statements were found. Q53 now also mentions the baggage report, which is true but not needed. Four new questions, about a lost cane, a damaged scooter, a cracked suitcase and a CPAP machine, were answered acceptably.

**The tuning score can no longer show how good the answers are.** There are now seven notes, all written after reading these questions. A fair measure of the answers needs new questions.

## Three designs compared

Five of the six misses on the first two held-back sets were rules that the search didn't find. So on December 26, 2026, the search was compared with two designs that can read all the rules, about 58,000 tokens. Both use the same prompt and notes.

On the tuning questions all three scored 40 of 40 citations and 10 of 10 refusals, so those couldn't separate them. The designs and the way to judge them were then committed (`2073197`), and 40 new questions were asked three times with each. Every answer was graded against a right answer written beforehand:

| Design | Right answers | Right citations | Right refusals |
|---|---|---|---|
| Search | 69 of 90 | 80 of 90 | 30 of 30 |
| Search, then all the rules if no answer is found | 79 of 90 | 90 of 90 | 30 of 30 |
| All the rules, with no search | 82 of 90 | 90 of 90 | 30 of 30 |

- **The search gave no answer 10 times, and missed the rule every time.** It happened on Q108, Q120 and Q127 in every run, and on Q121 in one. Reading all the rules answered all 10 correctly.
- **The retry never made an answer worse.** It also never turned a right refusal into a wrong answer, though five of the ten questions to refuse were near misses.
- **The retry can't fix a wrong answer,** because it only runs when there is none. All 11 of its imperfect answers came from the search.
- **All the rules and the retry are too close to separate:** 82 against 79, and most of the gap is one question, Q123.
- **Right citations overstate the answers.** Both designs that read all the rules cited the right section 90 times out of 90, but 8 and 11 of those answers were incomplete or wrong.
- **No design got Q114 or Q125 right.** Both rules depend on something that the passenger didn't say, and the answers don't explain all the cases.

[evals/README.md](../evals/README.md) lists every question that went wrong, and `evals/results` has every answer with its grade.
