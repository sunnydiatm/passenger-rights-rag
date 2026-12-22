# Search results

From `uv run -m passenger_rights.evaluate`, on the 16 answerable tuning questions. The held-back questions have not been scored. They are for the final result.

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

## What is left

The remaining misses are mostly about wording: "basically free" against "zero fare ticket", "ceiling" against "limits to liability". The next thing to test is having a language model put the question into the rules' wording before the search. That needs OpenRouter, so it belongs to phase 4.
