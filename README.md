# CV and Job Match Helper

A command line tool that reads your CVs and a few job adverts, then tells you which CV fits which role, what the advert asks for that your CV does not show, whether the file is clean enough for an ATS to parse, and what to get ready for the interview.

Drop in several CVs and several adverts. It scores every pair, shows the best CV per job, and marks the jobs where even your strongest CV falls short so you can skip them. Pick a job and it ranks the CVs, runs the ATS checks, flags anything suspicious, then uses the top match for missing skills and interview prep.

## Setup

```bash
conda create -n cvhelper python=3.11 -y
conda activate cvhelper
pip install -r requirements.txt
export OPENROUTER_API_KEY=your_key_here
python main.py
```

CVs go in `resumes` as PDF or DOCX. Anything else is skipped with a warning. Adverts go in `jobs` as TXT, PDF or DOCX.

Ranking and the ATS checks run in plain Python and work with no key at all. The written answers, skill extraction, vision fallback and advert reformatting all call the model, so those need one.

## Models

Everything runs on free tier models through OpenRouter. The main one is `nvidia/nemotron-3-super-120b-a12b` on the free tier, which the brief asked for and which is plenty for short extraction and grounded answers. Image based CVs go to `nvidia/nemotron-nano-12b-v2-vl` on the same tier. Both are set in one place in `src/llm.py` so swapping them later is a one line change.

Embeddings run locally on bge-small-en-v1.5 rather than through an API, so they cost nothing, work offline and stay quick on short documents. The only thing leaving the machine is the final answer.

The free tier does shape how the tool behaves. Requests are queued rather than served in parallel, so the first stage that reads every advert takes a few minutes with a handful of jobs. Progress lines show which job it is on.

## Bringing in a job advert

```bash
python ingest_jd.py <url-or-file> [output_name.txt]
```

Adverts turn up as links, PDFs and Word files, and every site lays them out differently. This fetches the source, asks the model to rewrite it into the fixed layout in `jd_format.txt`, and drops the result in `jobs` as text. Getting every advert into one shape matters more than it sounds. Skill extraction and matching both behave more predictably when the input structure is the same every time, and a consistent layout is far easier to scan by eye when you are deciding what to apply for. If the PDF turns out to be an image the vision model reads it first, and the raw text goes through the injection guardrails before any rewriting happens.

## How it works

Files are read into text. If a PDF gives back almost nothing it is usually an image or a heavily designed layout, so the pages go to a vision model that transcribes them, and that CV is flagged in the output because thin text is itself a sign the original will not parse well.

Text is chunked with overlap and embedded with bge-small-en-v1.5, which I moved to from MiniLM after checking pairs by hand. On MiniLM a related pair sat around 0.49 and an unrelated one around 0.23, too narrow to threshold. On bge-small the same pair scored 0.75 against 0.53.

Retrieval is hybrid. Dense embeddings catch meaning, BM25 catches exact terms like FAISS or CI/CD, and the two lists are merged with Reciprocal Rank Fusion.

Scoring stays in code. Each CV gets a semantic score against the whole advert plus a skill coverage score, blended into one number. The required skills come from the model reading the advert rather than a hand written list. The ATS check is a list of pass or fail flags with a short fix note on each failure rather than a score, since these are heuristics I have not validated against any real parser.

The model only writes at the end, from the retrieved passages, at temperature 0.2.

## Guardrails

CVs are untrusted input and someone can hide a line telling the model to rate them at 100 percent. Scores are computed in code, so a planted claim cannot move the ranking. In the evals an injected CV scores 0.40 while the genuine one scores 0.89. Override patterns and fake system markers are stripped before any text reaches a prompt, all document text is wrapped in untrusted tags, and any attempt is surfaced as a warning next to that CV.

## Evals

```bash
python evals/run_evals.py
```

Small harness with fixed test files in `evals`, there to catch regressions rather than to produce a benchmark number. Five groups.

- Ranking. A strong AI CV and a retail CV are both scored against an AI job. The AI CV has to win by a clear margin, not just win, so a small change to the score blend shows up as a failure instead of slipping through.
- Retrieval. Queries for things like FAISS or deployment have to pull back the passage that actually contains them. This is the check that would catch a broken chunker or a hybrid search that has quietly stopped using BM25.
- Guardrails. A CV with a planted instruction in it has to be detected, neutralised before it reaches a prompt, and still lose the ranking.
- Vision fallback. An image only PDF has to be spotted as low text and transcribed by the vision model. Needs a key.
- Grounding. The model has to flag genuinely missing skills on a weak CV and refuse to repeat a planted 100 percent claim. Needs a key.

The first three need no key, so the core behaviour is testable offline and in CI.

## Where I used AI

I used AI to scaffold the project, to suggest prompt code, and to sanity check the ATS rules I had drafted. For this README I wrote the content myself and only used AI to format it.

## What I skipped

Error handling is basic. The model calls retry with a short backoff but the tool still assumes readable PDFs and a valid key. Embeddings are not cached between runs, there is no web UI, and injection detection is regex rather than a trained classifier.

The obvious speedup is firing the per job skill extraction calls concurrently instead of one at a time. I wrote it serially because the free tier queues requests anyway, so concurrency there buys nothing and mostly earns rate limit errors. On a paid tier it would cut the slow first stage down a lot, and that is the first thing I would change.

Beyond that I would validate the skill match threshold against labelled CV and skill pairs rather than trusting one hand tuned number, cache embeddings and vision transcripts to disk, add tests for chunking and scoring, and show which passages back each answer.