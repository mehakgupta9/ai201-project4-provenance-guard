# Provenance Guard

Provenance Guard is a backend AI attribution system designed for creative writing platforms. It analyzes submitted text and estimates whether it is likely AI-generated, likely human-created, or uncertain. Rather than making absolute claims, the system combines multiple independent detection signals, produces a confidence score, displays a reader friendly transparency label, records every decision in a structured audit log, and allows creators to appeal classifications they believe are incorrect.

The goal of the project is not to perfectly detect AI-generated writing an unsolved research problem, but to build a transparent, trustworthy system that communicates uncertainty honestly while providing accountability through audit logging and an appeals process.

---

# Features

- Flask REST API
- Multi-signal AI attribution pipeline
- Groq Llama 3.3 (LLM-based detection)
- Stylometric heuristic analysis
- Confidence scoring with uncertainty
- Transparency labels
- Appeals workflow
- Rate limiting using Flask-Limiter
- Structured JSON audit log

---

# Architecture Overview

Every submission follows the pipeline below.

```
User submits text
        │
        ▼
POST /submit
        │
        ▼
Rate Limiter
        │
        ▼
Detection Pipeline
 ┌──────────────┴──────────────┐
 ▼                             ▼
LLM Signal             Stylometric Signal
        │                     │
        └──────────┬──────────┘
                   ▼
          Confidence Scoring
                   │
                   ▼
      Transparency Label Generator
                   │
                   ▼
          Structured Audit Log
                   │
                   ▼
            JSON API Response
```

If a creator disagrees with the classification, they may submit an appeal.

```
POST /appeal
      │
      ▼
Update Status
under_review
      │
      ▼
Append Appeal
to Audit Log
      │
      ▼
Confirmation Response
```

### Submission Flow

When a creator submits text through the `/submit` endpoint, the request first passes through the rate limiter. The submitted text is then analyzed independently by two detection signals: a Groq LLM classifier and a stylometric heuristic analyzer. Their outputs are combined into a confidence score, which determines the final attribution and transparency label. The result is written to the audit log before being returned to the user.

If the creator believes the decision is incorrect, they may submit an appeal through `/appeal`. The system updates the content status to `under_review`, records the creator's reasoning in the audit log, and preserves the original classification for future review.

---

# Detection Signals

## Signal 1 — Groq LLM Classification

### What it measures

The first signal uses Groq's Llama 3.3 70B model to analyze the overall writing style, coherence, tone, and semantic characteristics of the submitted text.

### Why I chose it

Large language models can recognize subtle stylistic patterns that are difficult to express using simple mathematical rules, such as repetitive phrasing, overly balanced structure, or generic wording.

### What it misses

LLM-based detection is not perfect. Highly polished human writing may appear AI-generated, while heavily edited AI-generated writing may appear completely human.

---

## Signal 2 — Stylometric Heuristics

### What it measures

The second signal analyzes measurable properties of the text:

- sentence length variance
- vocabulary diversity (type-token ratio)
- punctuation density

### Why I chose it

These statistical properties are independent of semantic meaning. Human writing often contains greater variation in sentence structure and vocabulary, while AI-generated text may be more uniform.

### What it misses

Stylometric analysis cannot understand meaning or creativity. It performs poorly on:

- poems
- song lyrics
- very short text
- intentionally minimalist writing

For this reason it is only used together with the LLM signal.

---

# Confidence Scoring

The system combines both detection signals into a single confidence score.

The LLM produces an attribution and confidence score.

The stylometric analysis produces an AI-likelihood score based on structural writing characteristics.

The combined AI score is computed by averaging both signals. The final attribution is then assigned using the following thresholds:

| Combined AI Score | Result |
|-------------------|--------|
| ≥ 0.75 | Likely AI-generated |
| ≤ 0.25 | Likely Human-created |
| 0.26 – 0.74 | Uncertain |

The confidence score reflects how strongly the two signals agree. High agreement produces higher confidence, while disagreement produces lower confidence and an **Uncertain** result.

## Validation

I tested the scoring function using multiple writing styles, including clearly AI-generated text, casual human writing, and formal academic writing.

### Example 1 – Lower-confidence result

**Input**

```text
ok so i finally tried that new ramen place downtown and honestly? underwhelming. the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after.
```
**Output**

```text
"attribution": "uncertain",
"combined_ai_score": 0.3,
"confidence": 0.7
```

The LLM classified the text as likely human-written, while the stylometric analysis remained uncertain because of structural characteristics. The final system correctly reduced confidence instead of making a strong claim.

---

### Example 2 – Higher-confidence result

**Input**

```text
Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment
```

**Output**

```text
"attribution": "uncertain",
"combined_ai_score": 0.68,
"confidence": 0.68,
```

Although the LLM strongly favored AI-generated content, the stylometric signal was less certain. The combined score therefore remained below the threshold for a high-confidence AI label, demonstrating that the system acknowledges uncertainty rather than forcing a binary decision.

---

# Transparency Labels

The transparency label shown to readers depends on the confidence score.

## High-confidence AI

> **Likely AI-Generated**
>
> Likely AI-Generated: Our analysis found strong indicators that this content was generated using artificial intelligence. Automated detection is not perfect, and creators may appeal this decision.

---

## High-confidence Human

> **Likely Human-Created**
>
> Likely Human-Created: Our analysis found strong indicators that this content was written by a human. No automated system can verify authorship with complete certainty.

---

## Uncertain

> **Authorship Uncertain**
>
> Authorship Uncertain: Our analysis found mixed or insufficient evidence to confidently determine whether this content was written by a human or generated by AI.
---

# API Endpoints

## POST /submit

Submits text for attribution analysis.

Request

```json
{
  "text": "...",
  "creator_id": "user123"
}
```

Returns

- content_id
- attribution
- confidence
- combined AI score
- transparency label
- signal details

---

## POST /appeal

Allows creators to contest a classification.

Request

```json
{
  "content_id":"...",
  "creator_reasoning":"..."
}
```

Returns

- confirmation message
- updated status
- appeal reasoning

---

## GET /log

Returns the structured audit log showing previous classifications and appeals.

---

# Appeals Workflow

If a creator believes the system has incorrectly classified their work, they may submit an appeal.

The appeal records:

- content ID
- creator reasoning
- original decision
- updated status

The system changes the content status from

```
classified
```

to

```
under_review
```

No automatic reclassification occurs. The original decision remains preserved in the audit log for future review.

---

# Rate Limiting

The `/submit` endpoint is limited to:

- **10 requests per minute**
- **100 requests per day**

These limits reflect realistic usage on a writing platform. Most creators submit only a small number of pieces of writing within a short period of time. The limits help prevent automated abuse, API flooding, and excessive use of the language model while allowing legitimate users to interact normally with the system.

When the rate limit is exceeded, the API returns:

```
429
```

---

# Audit Log

Every submission generates a structured JSON audit entry containing:

- timestamp
- content ID
- creator ID
- attribution result
- confidence score
- combined AI score
- LLM score
- stylometric score
- current status

Appeals also record:

- creator reasoning
- original classification
- updated status

This provides transparency and accountability for every decision made by the system.

---

# Known Limitations

One type of content that Provenance Guard may misclassify is **poetry**.

Poems frequently contain repetition, short sentences, unconventional punctuation, and highly creative vocabulary. These characteristics can resemble statistical patterns sometimes associated with AI-generated writing, causing the stylometric signal to become less reliable.

Another limitation is **professionally edited human writing**. Highly polished academic or professional writing may resemble AI-generated content because it follows consistent structure and formal language. Conversely, AI-generated writing that has been heavily edited by a human may become difficult to distinguish from authentic human writing.

---

# Spec Reflection

### How the specification helped

Writing the planning document before implementation made it much easier to build the system incrementally. Defining the architecture, confidence thresholds, API endpoints, and transparency labels early ensured that each milestone built naturally on the previous one instead of requiring major redesigns later.

### How implementation differed

My original confidence scoring formula produced very high confidence values even when the final attribution was **Uncertain**. During testing, I discovered that this contradicted the intended meaning of confidence in my planning document. I revised the scoring function so that uncertain classifications now receive lower confidence scores, making the implementation more consistent with the original design.

---

# AI Usage

AI assistance was used throughout development, but every generated component was reviewed and modified before integration.

### Instance 1

I used AI to generate the initial Flask application structure, including the `/submit` endpoint and the Groq API integration.

After reviewing the generated code, I modified the request validation, response format, and audit logging to match the API contract defined in my planning document.

---

### Instance 2

I used AI to generate the stylometric heuristic functions and the initial confidence scoring logic.

During testing, I discovered that the generated confidence formula assigned very high confidence values to uncertain classifications. I revised the scoring function manually so that uncertain predictions receive appropriately lower confidence scores, matching the thresholds defined in my specification.

