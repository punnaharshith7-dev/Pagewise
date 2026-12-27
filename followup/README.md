# Fresh evaluation | 27 December 2026

A second, AI-authored set of 25 curriculum questions tested the project at [3c52a98](https://github.com/punnaharshith7-dev/Pagewise/commit/3c52a98167359886f452d093ecafacbd1fe8eb80). It includes ten direct questions, ten questions that require multiple facts, and five requests for information the document does not provide. This is a supplementary check by ChatGPT/Codex in a Linux workspace. No candidate laptop measurements or independent human grading are claimed.

## Reproduce the comparison

After setup, close the app to free port 8766. From the repository root, run one of these commands.

- Windows — `.venv\Scripts\python.exe followup\run.py`
- Linux or macOS — `.venv/bin/python followup/run.py`

The script copies the unchanged app and index to a temporary directory, swaps in this folder's question set, runs both methods in fresh processes and tests the hybrid responses through the local HTTP endpoint. The original questions and runs stay intact. The three CSVs under [results](results) are replaced on rerun. Compare your results with the [original run](../runs/Evaluation.csv). The [new sheet](results/Evaluation.csv) has both complete excerpts, times, per-query sampled RSS and original scores. This set uses its own E, H and U identifiers.

## Results

| Set and metric | A · MiniLM cosine | B · MiniLM plus keyword score |
|---|---:|---:|
| Original questions, repeated | 21/25 | 24/25 |
| Fresh set, automated | 17/25 (68%) | 21/25 (84%) |
| Fresh set, after source review | 17/25 (68%) | 22/25 (88%) |
| Easy, reviewed | 9/10 | 9/10 |
| Hard, reviewed | 4/10 | 10/10 |
| Correct refusal | 4/5 | 3/5 |
| Wrong or insufficient passage, reviewed | 5/25 | 3/25 |
| Valid question declined | 3/20 | 0/20 |
| Fresh mean response time | 34.98 ms | 64.12 ms |
| Fresh maximum sampled RSS | 151.52 MiB | 151.59 MiB |

The original 50 outputs matched the original pages, excerpts and scores. The 25 fresh hybrid outputs matched the HTTP responses. All three unit tests passed. The fresh set and checks were written before inference. No model, weight, index, context window or threshold changed. The questions file's SHA-256 is `d7423c588190659f699321b43c6dbc7559db2f6ea1793474abbde869a07e440d`.

**One scoring correction.** The E07 key listed PDF pages 29 and 95. Method B returned PDF page 17, whose professional core table lists PCC CS-401 Discrete Mathematics, Semester IV, with four credits. The original check also missed the semester column in that row. The answer is supported by the [source PDF](https://www.aicte.gov.in/sites/default/files/Updated-AICTE%20-%20UG%20CSE.pdf#page=17). The raw zero stays in the CSV. Only the reviewed result credits it. No other scores changed.

## What to fix

1. **U05 · Attendance cutoff.** Page 20 connects FR to attendance shortage but gives no percentage. Nearby marks could be mistaken for attendance cutoffs. Require evidence linking the numeric value to attendance before returning a result.
2. **U03 · Coordinator contact.** Page 186 describes the SIP Cell without providing a WhatsApp number. Detect requests for contact details and require an explicit contact field before showing an excerpt.
3. **E05 · HCI prerequisite.** B matched a contents entry on page 11. A retrieved the right page but stopped above the answer. Downrank contents pages for factual questions and search adjacent passages for the requested field. Page 175 identifies Advanced Programming as the base course.

Hybrid retrieval recovered six hard cases, while one additional unanswerable question received a passage. Neither method invented a number on these five absent cases. Returning a genuine passage can still mislead. These rates are based on a small set and should be retested on unseen questions.

## Measurement

Linux x86-64, AMD EPYC 7763, CPython 3.12.16 in a clean virtual environment. One warm-up per process. Time covers encoding, ranking, evidence checks and excerpt selection. Memory is the largest process RSS sample taken after a response. Startup, HTTP and rendering are excluded from reported timings. Each method ran once per set, so latency can vary with host load. The machine ran with a locally installed model and an existing index. No cloud inference was used.
