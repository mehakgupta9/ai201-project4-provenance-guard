import os
import json
import re
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def llm_detection_signal(text):
    prompt = f"""
You are part of a content provenance system.

Classify the following writing as one of:
- likely_ai
- likely_human
- uncertain

Return ONLY valid JSON in this format:

{{
  "attribution": "likely_ai | likely_human | uncertain",
  "llm_score": 0.0,
  "reason": "short explanation"
}}

The llm_score should be between 0 and 1.
Higher means stronger confidence in your chosen attribution.

Text:
{text}
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    raw_output = response.choices[0].message.content

    try:
        result = json.loads(raw_output)
    except json.JSONDecodeError:
        result = {
            "attribution": "uncertain",
            "llm_score": 0.5,
            "reason": "Model response was not valid JSON."
        }

    return result


def stylometric_signal(text):
    words = re.findall(r"\b\w+\b", text.lower())
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if len(words) < 20 or len(sentences) < 2:
        return {
            "stylometric_attribution": "uncertain",
            "stylometric_score": 0.5,
            "details": {
                "reason": "Text is too short for reliable stylometric analysis."
            }
        }

    unique_words = len(set(words))
    type_token_ratio = unique_words / len(words)

    sentence_lengths = [
        len(re.findall(r"\b\w+\b", sentence.lower()))
        for sentence in sentences
    ]

    avg_sentence_length = sum(sentence_lengths) / len(sentence_lengths)

    sentence_variance = sum(
        (length - avg_sentence_length) ** 2
        for length in sentence_lengths
    ) / len(sentence_lengths)

    punctuation_count = len(re.findall(r"[,;:!?]", text))
    punctuation_density = punctuation_count / len(words)

    ai_likelihood = 0.0

    # AI writing often has more uniform sentence lengths.
    if sentence_variance < 20:
        ai_likelihood += 0.35
    elif sentence_variance < 50:
        ai_likelihood += 0.20
    else:
        ai_likelihood += 0.05

    # AI writing can have lower vocabulary diversity.
    if type_token_ratio < 0.55:
        ai_likelihood += 0.35
    elif type_token_ratio < 0.70:
        ai_likelihood += 0.20
    else:
        ai_likelihood += 0.05

    # AI writing may have smoother, less expressive punctuation.
    if punctuation_density < 0.08:
        ai_likelihood += 0.30
    elif punctuation_density < 0.14:
        ai_likelihood += 0.15
    else:
        ai_likelihood += 0.05

    ai_likelihood = round(ai_likelihood, 2)

    if ai_likelihood >= 0.65:
        stylometric_attribution = "likely_ai"
    elif ai_likelihood <= 0.35:
        stylometric_attribution = "likely_human"
    else:
        stylometric_attribution = "uncertain"

    return {
        "stylometric_attribution": stylometric_attribution,
        "stylometric_score": ai_likelihood,
        "details": {
            "type_token_ratio": round(type_token_ratio, 2),
            "sentence_variance": round(sentence_variance, 2),
            "punctuation_density": round(punctuation_density, 2),
            "sentence_lengths": sentence_lengths
        }
    }


def combine_signals(llm_result, stylometric_result):
    llm_attribution = llm_result.get("attribution", "uncertain")
    llm_score = float(llm_result.get("llm_score", 0.5))

    stylometric_attribution = stylometric_result.get(
        "stylometric_attribution",
        "uncertain"
    )
    stylometric_score = float(stylometric_result.get("stylometric_score", 0.5))

    if llm_attribution == "likely_ai":
        llm_ai_score = llm_score
    elif llm_attribution == "likely_human":
        llm_ai_score = 1 - llm_score
    else:
        llm_ai_score = 0.5

    combined_ai_score = round((llm_ai_score + stylometric_score) / 2, 2)

    if combined_ai_score >= 0.75:
        final_attribution = "likely_ai"
        confidence = combined_ai_score

    elif combined_ai_score <= 0.25:
        final_attribution = "likely_human"
        confidence = round(1 - combined_ai_score, 2)

    else:
        final_attribution = "uncertain"

        # Uncertain should have LOW confidence, not high confidence.
        confidence = round(abs(combined_ai_score - 0.5) + 0.5, 2)

        # Keep uncertain confidence below high-confidence threshold.
        confidence = min(confidence, 0.74)

    return {
        "attribution": final_attribution,
        "confidence": confidence,
        "combined_ai_score": combined_ai_score
    }


def analyze_content(text):
    llm_result = llm_detection_signal(text)
    stylometric_result = stylometric_signal(text)
    combined_result = combine_signals(llm_result, stylometric_result)

    return {
        "final": combined_result,
        "signals": {
            "llm": llm_result,
            "stylometric": stylometric_result
        }
    }


def generate_transparency_label(attribution, confidence):
    if attribution == "likely_ai" and confidence >= 0.75:
        return {
            "label_type": "high_confidence_ai",
            "label_text": "Likely AI-Generated: Our analysis found strong indicators that this content was generated using artificial intelligence. Automated detection is not perfect, and creators may appeal this decision."
        }

    if attribution == "likely_human" and confidence >= 0.75:
        return {
            "label_type": "high_confidence_human",
            "label_text": "Likely Human-Created: Our analysis found strong indicators that this content was written by a human. No automated system can verify authorship with complete certainty."
        }

    return {
        "label_type": "uncertain",
        "label_text": "Authorship Uncertain: Our analysis found mixed or insufficient evidence to confidently determine whether this content was written by a human or generated by AI."
    }