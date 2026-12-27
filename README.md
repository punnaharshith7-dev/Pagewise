# Pagewise · A local curriculum assistant

Which rule applies, and where can I check it? Pagewise returns one or more passages from the 214-page AICTE 2022 CSE model curriculum and its PDF page. The **Read source text** button expands the local, whitespace-normalized text. A college can adopt different rules. Check the local handbook before advising a student.

![Pagewise showing the industrial visit rule on page 19](preview.png)

## Submission evaluation · 25 questions

[Questions, references, scores and full excerpts](runs/Pagewise-Harshith-Punna-25-Questions.csv) · [Previous run](https://github.com/punnaharshith7-dev/Pagewise/tree/7631e3d37ca99f05b722dcdb4969eada504e7e39)

Harshith Punna supplied the questions. ChatGPT/Codex ran Pagewise on Linux and reviewed the excerpts against the original answer key. After inspecting the failures, we changed retrieval and kept all questions, expected answers and grading rules fixed. **24/25 (96%) is a development result on these particular questions.** Test on new questions before estimating performance in use.

| Measure | Dense | Prior hybrid | Updated hybrid |
|---|---:|---:|---:|
| Full answers or correct refusals | 10/25 | 13/25 | 24/25 |
| Easy | 5/10 | 5/10 | 10/10 |
| Hard | 1/10 | 4/10 | 9/10 |
| Correct refusals | 4/5 | 4/5 | 5/5 |
| Incomplete or incorrect excerpts | 9/25 | 8/25 | 1/25 |
| Mean warm response | 56.50 ms | 43.31 ms | 28.66 ms |
| Highest sampled RSS | 140.78 MiB | 140.80 MiB | 140.86 MiB |

The two outer columns are new measurements. The middle column comes from the earlier run. Each method had one warm-up in a separate process. Host load varies. An answer requires full evidence for one point. Partial evidence earns zero. Questions outside the document require a refusal. No generated facts were observed. Q20 returned an incomplete passage on machine learning because a comparable standalone AI syllabus could not be established. That case still counts as a miss.

### What changed

1. **Q17 · Comparing subjects.** The earlier result named both subjects without describing them. Pagewise now indexes course headings and presents separate excerpts for Computer Networks and Operating Systems with citations to pages 141 and 129.
2. **Q13 · Credit breakdown.** A heading alone used to outrank the table. Section search now retrieves the category rows and the total on page 15. Check that the seven credit-bearing categories add up to 163.
3. **Q23 · Wi-Fi password.** Pagewise previously showed a signal measurement exercise. It now declines credential requests before searching.

The section rules depend on this curriculum's formatting. They can miss other wording or choose an unrelated section. A separate subject heading does not guarantee an answer. For incomplete comparisons, check whether both courses have their own syllabi before combining evidence.

Run `python check_submission.py` after setup. It checks all 50 outputs and citations against the reviewed CSV and reports how many saved passes were reproduced. A changed excerpt requires fresh review. The app never reads the answer key.

## Separate development results · 75 checks

[Full comparison and citations](runs/10-Retrieval-Checks.csv) · Run `python verify.py` in the activated environment with the app closed to repeat all 75 checks. The app uses the improved hybrid retrieval by default.

| Test set | Dense A | Prior hybrid | Improved B | Mean B time | Max sampled B RSS |
|---|---:|---:|---:|---:|---:|
| Reworded | 18/25 | 20/25 | 25/25 | 71.42 ms | 142.22 MiB |
| Original | 21/25 | 24/25 | 24/25 | 75.34 ms | 141.72 MiB |
| Follow-up | 17/25 | 21/25 | 24/25 | 54.14 ms | 142.01 MiB |

The updated app passed **73 of 75 automated checks** including all 15 expected refusals. Each returned passage matched the cited page in the local index. The original and reworded questions cover the same topics. These are development checks used to improve the code. Accuracy on unseen questions remains unknown. ChatGPT/Codex ran this comparison on Linux x86-64 with Python 3.12.16. Time excludes model loading and HTTP. Host load varies.

The previous hybrid scores use the unadjusted checks from [the earlier version](https://github.com/punnaharshith7-dev/Pagewise/tree/a75346e33308863a1fec1d9dce9e9ce946cb4ef0). The model, source index, questions and scoring rules stayed fixed. The new search favours passages containing a requested quantity and unit, keeps short pages together and extends comparisons. For example, the Mode 4 passage now includes the next sentence with the Mode 3 figure. Percentage and phone queries require matching evidence formats.

Two checks still fail. Original H06 declines a valid question about credit transfer. A second search for the re-entry rule could recover it. Follow-up E05 returns a contents page instead of the prerequisite. Ranking the section body above its contents entry could help. Numerical evidence can also describe the wrong topic, so check the cited passage before advising a student.

## Run on Windows

Use 64-bit Python 3.12. Extract the folder to a writable location and double-click **START.bat**. The first launch creates a virtual environment and downloads Python packages including an 83.5 MB model wheel. The index is already built. After setup, disconnect from the internet and open http://127.0.0.1:8766 if needed. Stop with Ctrl+C. Use **MEASURE.bat** to regenerate the CSVs. Installation time depends on the connection. No GPU, API keys, PDF download or model server required.

## Run on Linux or macOS

Use Python 3.12 in the project directory.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
python -m pip install --only-binary=:all: --no-deps gt-all-minilm-l6-v2==0.1.0
python app.py
```

The model wheel supplies files only. The app reads the tokenizer and SafeTensors weights directly. Pinning the version and checking both digests makes a changed download visible. On a slow network, retry the setup step. A port conflict means a previous copy may still be running.

## Try these first

* “How frequently must each branch arrange an industrial visit?” → PDF 19. The source calls for one per semester per branch.
* “How do faculty mentor and senior student buddy group sizes differ after SIP?” → PDF 186. About 20 versus about 5 students.
* “How much is the hostel security deposit in rupees?” → insufficient evidence.

## How it works

1. **build.py** extracts the [public AICTE 2022 curriculum](https://www.aicte.gov.in/sites/default/files/Updated-AICTE%20-%20UG%20CSE.pdf) with Poppler. Chunks are 82 words at most, stride 43, never crossing a page. The 1,016 passages and normalized 384-dimensional vectors are cached. Tiny, blank or title-only pages may yield no passage. To rebuild, install Poppler, download the linked edition and run `python build.py curriculum.pdf`. The file hash must match. This step is optional.
2. **encoder.py** implements six bidirectional Transformer layers from [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) with NumPy and tanh GELU. The encoder uses about 22.7 million parameters, mean pooling and L2 normalization. It is an open-source encoder language model for extractive QA. It does not generate prose. Weight source [PyPI repackaging](https://pypi.org/project/gt-all-minilm-l6-v2/0.1.0/). Upstream model license [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
3. **engine.py** first checks for credential requests and searches identified course sections, semester tables, bibliographies and other structured entries for matching hybrid queries. If no rule applies, it scores each passage by cosine similarity. Method B adds 0.42 times a BM25-style score normalized by query IDF. Exact tokens can rescue short terms. The base rule requires similarity of at least 0.28 and either coverage of 0.34 or similarity of 0.65. Hybrid retrieval also accepts three matching terms with similarity of at least 0.42 and coverage of 0.25, subject to the format checks above. These are development heuristics. A refusal does not prove that a rule is absent.
4. Extend the top window to catch nearby semester headings and sentence endings. The UI highlights a sentence by token overlap only. Read the complete excerpt for exceptions. Tables are flattened. This version cannot synthesize distant passages.
5. **app.py** serves only the interface and the local inference route on loopback. No analytics, question log or external UI libraries. The single-user demo has no identity or access management. Do not index confidential records on shared machines.

## Reproduce

In the activated environment, run `python -m unittest -v`, `python benchmark.py`, then `python score.py`. Each method runs in its own Python process with one warm-up. The tests and references live in questions.txt and are never loaded by the assistant. E, H and U mean easy, hard and absent. For answerable cases, the page must match and all semicolon-separated text checks must pass. Slashes separate alternatives. Check partial answers by reading the actual passages too. Preserve trailing spaces in the semester check. For U cases only refusal passes.

**runs/Evaluation.csv** joins the full outputs. A = dense, B = hybrid. 1 means pass. Times cover retrieval through excerpt construction, excluding initialization and rendering. Memory is process RSS sampled after each query, not a transient peak. Unsupported is a conservative flag for any returned excerpt that fails the rubric. It can flag irrelevant passages that contain no invented facts. Report incorrect acceptance on U questions separately. The 25 AI-assisted development cases influenced excerpt boundaries and scoring checks. Use a blind second set before deployment.

**runs/Universities.csv** lists the 25 pilot candidates. Change the weights in score.py and rerun to inspect ranking sensitivity. Public inputs in universities.csv come from the NIRF 2025 University table via [Know More India](https://knowmoreindia.com/colleges/rankings?category=university&source=nirf&year=2025). The candidate set includes private deemed universities and private state universities. No institution was contacted.

## Credits and scope

**Harshith Punna · Hyderabad**

I spent about two hours reviewing the code and results, testing Pagewise on my laptop and writing my own questions. The scores reported here come from the separate Linux benchmark.

I used ChatGPT for transcription. ChatGPT/Codex helped with implementation, research and demo materials, drafted the earlier development sets and ran the Linux evaluations.

The model, AICTE source text and NIRF data retain their respective owners’ rights. This independent prototype has no official connection to AICTE or the universities.

## Earlier results before the retrieval update

The following reports describe the previous code. Rerunning their scripts uses the current engine.

### Second evaluation

[25 fresh questions, full answers and failure analysis](followup/README.md) · The unchanged hybrid search passed 21/25 automated checks and 22/25 after checking an alternate valid citation. Two missing-answer cases still returned related passages. See the separate results for the trade-off between finding more answers and declining appropriately.

### Does wording change the result?

The [comparison sheet](runs/09-Reworded-Questions.csv) pairs each original question with a student-style variant and keeps the same scoring checks. This tests the same 25 topics again. It does not measure performance on unseen topics.

| Linux reference run | Dense | Hybrid |
|---|---:|---:|
| Original wording | 21/25 | 24/25 |
| Revised wording | 18/25 (72%) | 20/25 (80%) |
| Easy | 8/10 | 8/10 |
| Hard | 5/10 | 7/10 |
| Correct refusals | 5/5 | 5/5 |
| Incomplete or off-topic excerpts | 6/25 | 4/25 |
| Answerable question declined | 1/20 | 1/20 |
| Mean warm response | 33.66 ms | 55.30 ms |
| Highest sampled process RSS | 151.46 MiB | 151.45 MiB |

Hybrid search recovered two hard answers on the revised wording. It found both assessment weights and the advice for affiliated colleges. Both methods returned 19 passages. All 38 were present in their cited page text, yet several missed the requested fact. Each hybrid answer also matched the response from the running app.

Three fixes to test first

1. **H09.** The excerpt gave the Mode 4 figure and cut off just before Mode 3. Fetch the next sentence when a comparison contains only one side.
2. **E02.** A company chairman appeared in the returned committee list. Preserve the table heading and first row so the reader can identify the committee chair.
3. **E06.** The search found UHV-II instead of the UHV-I induction hours. Keep module numbers in the match and require the requested unit.

After setup, stop the app and run `python rephrase.py` in the activated environment. This replaces only the comparison CSV. Scores use the same page, text and refusal checks described above. The script reads the original scores from `runs/Evaluation.csv`. ChatGPT/Codex drafted these variants and ran the comparison on Linux x86-64 with Python 3.12.16.
