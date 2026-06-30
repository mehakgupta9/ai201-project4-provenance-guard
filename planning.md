# Provenance Guard – Planning Document

## Project Overview

Provenance Guard is a backend attribution system designed for platforms where users share original creative writing, such as poems, short stories, essays, or blog posts. Rather than making absolute claims about authorship, the system estimates whether submitted content is **likely AI-generated**, **likely human-created**, or **uncertain**, while communicating its confidence transparently.

The system combines multiple independent detection signals, produces confidence scores that acknowledge uncertainty, displays reader-friendly transparency labels, records every decision in an audit log, and provides an appeals workflow for creators who believe their work has been misclassified.

The goal is not to perfectly detect AI-generated content—an unsolved research problem—but to build a trustworthy engineering system that communicates uncertainty honestly and gives creators a fair path to challenge automated decisions.

---

# Detection Signals

Provenance Guard uses **two independent detection signals**. These signals capture different characteristics of the submitted writing so that the final decision is more reliable than relying on either signal alone.

## Signal 1 — Groq LLM Classification

### What it measures

This signal uses the Groq API (Llama 3.3 70B) to analyze the overall writing style, organization, coherence, and semantic patterns of the submitted text.

Rather than measuring simple statistics, the language model evaluates whether the writing resembles human-authored text or AI-generated content based on patterns learned during training.

### Output

```text
Label:
- human
- ai
- uncertain

Confidence:
0.0 – 1.0
```

Example:

```json
{
    "label": "human",
    "confidence": 0.82
}
```

### Why this signal helps

Large language models recognize subtle stylistic patterns that are difficult to capture with simple mathematical rules.

Examples include:

- repetitive sentence structures
- overly balanced paragraphs
- generic transitions
- predictable organization
- lack of personal voice

### Blind Spot

This signal is not perfect.

Strong human writers may produce polished writing that resembles AI-generated text.

Likewise, AI-generated writing that has been heavily edited by a human may appear completely human-written.

Therefore, this signal should never be used alone.

---

## Signal 2 — Stylometric Heuristics

### What it measures

This signal measures statistical properties of the writing instead of its meaning.

The features include:

- sentence length variation
- vocabulary diversity (Type-Token Ratio)
- punctuation density

These characteristics often differ between human writing and AI-generated writing.

### Output

```text
AI likelihood score:
0.0 – 1.0
```

Example:

```json
{
    "score": 0.71,
    "details":
    {
        "sentence_variance": 15.2,
        "type_token_ratio": 0.58,
        "punctuation_density": 0.11
    }
}
```

### Why this signal helps

Human writing is usually more varied.

AI-generated text often contains:

- similar sentence lengths
- smoother transitions
- less vocabulary variation
- more uniform structure

Measuring these characteristics provides an independent structural signal.

### Blind Spot

Stylometric analysis cannot understand meaning or creativity.

Examples where it may fail include:

- poems
- lyrics
- intentionally minimalist writing
- short submissions

It should therefore only be combined with another signal.

---

## Combining Detection Signals

Each signal produces an independent result.

The system combines them using equal weighting.

```
Final Score

=
(LLM Confidence + Stylometric Score)
/ 2
```

If both signals agree, the confidence increases.

If the signals disagree, the confidence is reduced and the system prefers the **uncertain** label instead of making a strong claim.

This design intentionally reduces false positives.

---

# Uncertainty Representation

The confidence score communicates how strongly the system believes its prediction.

The score is **not** a probability that the content is AI-generated.

Instead, it reflects the degree of agreement between the detection signals.

## Confidence Meaning

| Confidence | Meaning |
|------------|---------|
| 0.90 – 1.00 | Very strong agreement between signals |
| 0.75 – 0.89 | Strong evidence |
| 0.60 – 0.74 | Mixed evidence |
| 0.40 – 0.59 | Significant disagreement |
| Below 0.40 | Very weak evidence |

### Thresholds

| Confidence | Final Label |
|------------|-------------|
| ≥ 0.75 and AI score higher | Likely AI-generated |
| ≥ 0.75 and Human score higher | Likely Human-created |
| 0.40 – 0.74 | Uncertain |

The system intentionally reserves strong labels for situations where both signals agree.

Whenever the evidence is mixed, Provenance Guard returns **Uncertain** instead of making a potentially harmful incorrect attribution.

---

# Transparency Label Design

The transparency label is written for ordinary readers rather than technical users.

It explains the system's conclusion without claiming certainty.

## High Confidence AI

> **Likely AI-Generated**
>
> Our analysis found strong indicators that this content was generated using artificial intelligence. Automated detection is not perfect, and creators may appeal this decision.

---

## High Confidence Human

> **Likely Human-Created**
>
> Our analysis found strong indicators that this content was written by a human. No automated system can verify authorship with complete certainty.

---

## Uncertain

> **Authorship Uncertain**
>
> Our analysis found mixed or insufficient evidence to confidently determine whether this content was written by a human or generated by AI.

---

# Appeals Workflow

Automated systems can make mistakes.

To ensure fairness, Provenance Guard allows creators to appeal a classification.

## Who may appeal?

The original creator of the submitted content.

---

## Information Required

The appeal includes:

- Content ID
- Creator explanation
- Optional supporting evidence (future extension)

Example:

```json
{
    "content_id":"abc123",
    "reason":"I wrote this poem over several months and have earlier drafts."
}
```

---

## What the system does

When an appeal is received:

1. stores the creator's explanation
2. updates the content status

```
classified
↓

under_review
```

3. records the appeal inside the audit log
4. preserves the original classification
5. returns confirmation to the creator

The system does **not** automatically reclassify the content.

---

## Human Reviewer View

A reviewer opening the appeal queue would see:

- Content ID
- Original submission
- Original classification
- Confidence score
- Individual signal outputs
- Timestamp
- Appeal explanation
- Current status

---

# Anticipated Edge Cases

## Edge Case 1 — Poetry

Poems often contain:

- repetition
- short sentences
- unusual punctuation

Stylometric heuristics may incorrectly classify these as AI-generated.

---

## Edge Case 2 — Professional Editing

A human author may heavily revise their writing until it becomes extremely polished.

The language model may incorrectly identify it as AI-generated.

---

## Edge Case 3 — AI Writing Edited by Humans

A creator may substantially rewrite AI-generated text.

Both signals may become less certain, causing the system to return **Uncertain**.

---

## Edge Case 4 — Very Short Text

Examples:

- tweets
- short captions
- headlines

There is insufficient information for stylometric analysis, making confidence scores less reliable.

---

# Architecture

## Submission Flow

```text
                         RAW TEXT
                            │
                            ▼
                    POST /submit
                            │
                            ▼
                     Rate Limiter
                            │
                            ▼
                  Detection Pipeline
                   ┌──────────┴──────────┐
                   ▼                     ▼
          Groq LLM Signal      Stylometric Signal
                   │                     │
                   └──────────┬──────────┘
                              ▼
                  Confidence Scoring Engine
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

---

## Appeal Flow

```text
Creator
   │
   ▼
POST /appeal
   │
   ▼
Validate Request
   │
   ▼
Status → under_review
   │
   ▼
Append Appeal to Audit Log
   │
   ▼
Return Confirmation
```

---

### Architecture Narrative

When a creator submits content, the request first passes through the rate limiter before entering the multi-signal detection pipeline. The Groq language model and the stylometric heuristics independently analyze the text, and their outputs are combined into a confidence score. Based on this confidence, the system generates a reader-friendly transparency label, records the decision in the audit log, and returns the final result.

If the creator disagrees with the decision, they may submit an appeal. The appeal updates the content's status to **under_review**, records the creator's explanation in the audit log alongside the original decision, and returns confirmation without automatically changing the classification.

---

# AI Tool Plan

## Milestone 3 — Submission Endpoint & First Detection Signal

### Sections to Provide

- Detection Signals
- Architecture Diagram

### AI Request

Generate:

- Flask application skeleton
- POST `/submit`
- Groq detection function
- JSON response format

### Verification

Test with several pieces of writing.

Verify that:

- endpoint accepts requests
- Groq returns valid labels
- API returns structured JSON

---

## Milestone 4 — Second Signal & Confidence Scoring

### Sections to Provide

- Detection Signals
- Uncertainty Representation
- Architecture Diagram

### AI Request

Generate:

- stylometric analysis function
- confidence scoring logic
- signal combination function

### Verification

Test with:

- clearly human writing
- clearly AI-generated writing
- mixed examples

Verify that confidence scores change meaningfully and uncertain cases receive lower confidence.

---

## Milestone 5 — Production Layer

### Sections to Provide

- Transparency Labels
- Appeals Workflow
- Architecture Diagram

### AI Request

Generate:

- transparency label generation
- POST `/appeal`
- audit logging
- rate limiting

### Verification

Confirm that:

- all three transparency labels can be produced
- appeals change status to `under_review`
- audit log records classifications and appeals correctly
- rate limiting blocks excessive requests

