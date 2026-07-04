# Autonomous Document Agent

## The 30-Second Pitch

You send a sentence to an API. The agent thinks about it, breaks it into sections, writes each one, checks its own work, fixes what sucks, and hands you a formatted Word document. No copy-paste. No formatting. No "please write me a proposal" back-and-forth with ChatGPT.

**The interesting part:** it doesn't just write - it *reviews itself*. A separate QA node reads every section and decides if it's actually good. If not, it loops back and rewrites. Most agent demos skip this step. I didn't.

---


## How It Works

```mermaid
flowchart TD
    START([START]) --> PLANNER[Planner<br/>Analyze request &<br/>generate ExecutionPlan]
    PLANNER --> WRITER[Writer<br/>Generate section content]
    WRITER --> REVIEWER[Reviewer<br/>QA check with<br/>pass/fail feedback]
    REVIEWER -->|FAIL| WRITER
    REVIEWER -->|PASS| NEXT{More tasks?}
    NEXT -->|Yes| WRITER
    NEXT -->|No| BUILDER[Builder<br/>Compile into .docx]
    BUILDER --> END([END])
```

1. **Planner** - LLM reads your request and outputs a structured plan: document title + ordered list of sections with descriptions. This is *autonomous* planning, not a hardcoded template.
2. **Writer** - Generates one section at a time, aware of previous sections so it doesn't repeat itself.
3. **Reviewer** - Compares the section against its original goal. Returns structured JSON: `{"is_pass": true/false, "feedback": "..."}`. If it fails, the writer rewrites with feedback.
4. **Builder** - Parses markdown (`**bold**`, `*italic*`, headings, bullet lists) into a proper Word document with title page and table of contents.

---


## Demo

[![Watch the demo](https://img.youtube.com/vi/eH8TIxspRz8/0.jpg)](https://www.youtube.com/watch?v=eH8TIxspRz8)

*Click the thumbnail above to watch the full walkthrough on YouTube.*



### Generated Document Examples (screenshots)

| | | | | |
|:---:|:---:|:---:|:---:|:---:|
| ![alt text](<assets/image 0 .png>) | ![alt text](<assets/image 1 .png>) | ![alt text](<assets/image 2.png>) | ![alt text](<assets/image 3.png>) | ![alt text](<assets/image 4.png>) |

---

## Reflection / Self-Check

Most LLM pipelines look like this:

```
Prompt -> LLM -> Output -> Ship it
```

Mine looks like this:

```
Prompt → LLM → Output → Review → (Pass? Ship : Rewrite)
```

The reviewer is a separate LLM call with a different prompt - it's told to be a "critical QA engineer," not a helpful assistant. It asks hard questions: *Does this actually address the task description? Is it detailed enough? Is it just filler?*

**Why this matters:** I tested the pipeline without the reviewer. The output looked great - professional tone, good structure - but one section was completely off-topic. The writer had drifted into generic cloud migration advice when the task asked for a specific cost breakdown. The reviewer caught it. The writer fixed it. The final document was actually useful.

**The tradeoff:** It's slower. Each section now takes 2–3 LLM calls instead of 1. With Ollama locally, that's noticeable. But correctness > speed for document generation. I'd rather wait 30 seconds and get something right than get garbage instantly.

---

## Project Structure

```
autonomous-doc-agent/
├── main.py              # FastAPI - just routes and FileResponse
├── agent.py             # LangGraph nodes + the compiled state graph
├── models.py            # Pydantic schemas (AgentState, ExecutionPlan, etc.)
├── document_builder.py  # .docx generation with markdown→Word parsing
├── config.py            # LLM init - swap Ollama/Groq/Gemini in one line
├── requirements.txt
└── README.md
```

I split it into files because stuffing everything into `main.py` is fine for a prototype but looks lazy in a portfolio. Each file does one thing.

---

## Quick Start

```bash
# 1. Install
pip install -r requirements.txt

# 2. Pick your LLM
# Option A: Ollama (free, local, slow if you don't have expensive GPU)
ollama pull dolphin-phi:latest

# Option B: Groq (free tier, fast but probably gonna fail in middle due to token limit)
# Set GROQ_API_KEY in .env and change MODEL_NAME in config.py

# 3. Run
python main.py
# → http://localhost:8000
```

Test it:
```bash
curl -X POST "http://localhost:8000/agent"   -H "Content-Type: application/json"   -d '{"request": "Write a project proposal for migrating our data warehouse to AWS"}'   --output proposal.docx
```

Or open `http://localhost:8000/docs` for the Swagger UI.

---

## What I Tested It With

**Standard:**
> "Write a project proposal for implementing a new centralized Employee Onboarding Portal for our HR department. Include project objectives, core system features, a 3-month phased timeline, and a high-level budget."

**Complex:**
> "Create a business report for a startup launching a sustainable packaging product line. Include market analysis, competitive landscape, regulatory considerations, financial projections, and a go-to-market strategy. Make it suitable for investors."

The second one is intentionally vague. No company name, no numbers, no target market. The agent has to make reasonable assumptions and build its own plan. That's where autonomous planning shines - and where a template would break.

---

## Tech Stack & Why

| Tool | Reason |
|------|--------|
| **FastAPI** | Modern, async, auto-generated docs. Not Flask. |
| **LangGraph** | Best Stateful cyclical workflows. A simple chain can't do `write -> review -> rewrite`. Almost perfect framework of this project|
| **LiteLLM** | One interface for Ollama, Groq, Gemini (it's universal proxy). Swap providers with one env var. |
| **Pydantic v2** | `with_structured_output` forces the LLM to return valid JSON. No regex hell. |
| **python-docx** | Word is still the corporate standard. |
| **loguru** | Better than `print()` with zero configuration. |

---


## What I'd Add Next (or I thought of)

- **Streaming** - the API blocks until the whole doc is done. With Ollama that's painful. Progress updates would help.
- **RAG** - ingest company style guides or past documents so the tone doesn't sound like generic LLM output.
- **PDF and other export** - some people want PDFs. `python-docx` + `docx2pdf` or WeasyPrint would cover it.
- **Better reviewer** - right now it passes/fails. I'd add a scoring system (1–10) and only rewrite if it's below a threshold, to avoid endless loops.
- **Search Tool** - by adding online searching tool it gate current knowladge too thats make it able to create more accurate and better document.   
---

