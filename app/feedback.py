import google.generativeai as genai
import json
from typing import Dict, List

# Configure the API key
genai.configure(api_key="AIzaSyDUgRVF56E8akDsC2fhYwkBNoijSlcS5Co")

# Initialize the model
model = genai.GenerativeModel('gemini-1.5-flash')

def _format_sentence_line(sentence: Dict) -> str:
    text = sentence.get("text", "").strip()
    fillers = sentence.get("filler_count", 0)
    label = sentence.get("disfluency_label", "").strip()
    score = sentence.get("disfluency_score", sentence.get("score", None))
    score_str = f", score: {round(score, 3)}" if isinstance(score, (int, float)) else ""
    return f"- text: {text} (filler_count: {fillers}, disfluency_label: {label}{score_str})"


def get_feedback(json_input, question: str) -> str:
    """
    Generate improvement feedback for a student's spoken/written answer.

    Parameters:
        json_input: Either a dict containing analysis, or a path to JSON file.
        question:  The original question the student answered.

    Returns:
        Model-generated feedback text focused on improving delivery and content.
    """
    if isinstance(json_input, str):
        with open(json_input, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json_input

    sentences: List[Dict] = data.get("sentences", [])
    summary: Dict = data.get("summary", {})

    total_sentences = summary.get("total_sentences", len(sentences))
    total_fillers = summary.get("total_fillers", sum(s.get("filler_count", 0) for s in sentences))

    # Identify potentially problematic lines (high fillers, DISFLUENT label, or low score)
    def score_value(s: Dict) -> float:
        val = s.get("disfluency_score", s.get("score", 1.0))
        try:
            return float(val)
        except Exception:
            return 1.0

    flagged = [
        s for s in sentences
        if s.get("filler_count", 0) > 0 or str(s.get("disfluency_label", "")).upper() == "DISFLUENT" or score_value(s) < 0.8
    ]

    # Rank by filler_count desc, DISFLUENT first, then by ascending score
    flagged.sort(key=lambda s: (
        -(s.get("filler_count", 0)),
        0 if str(s.get("disfluency_label", "")).upper() == "DISFLUENT" else 1,
        score_value(s)
    ))

    flagged_preview = "\n".join(_format_sentence_line(s) for s in flagged[:12]) if flagged else "(No notable disfluencies detected)"

    # Provide a compact preview of first few and last few lines to give context
    context_preview_items = sentences[:3] + (sentences[-3:] if len(sentences) > 3 else [])
    context_preview = "\n".join(_format_sentence_line(s) for s in context_preview_items)

    prompt = f"""
You are a communication coach. Provide concise, actionable feedback to improve a student's answer delivery and clarity based on quantitative analysis and the original prompt.

Question:
"""
    prompt += question.strip() + "\n\n"
    prompt += "Overall metrics:\n"
    prompt += f"- total_sentences: {total_sentences}\n- total_fillers: {total_fillers}\n\n"
    prompt += "Context preview (selection):\n" + context_preview + "\n\n"
    prompt += "Flagged lines (focus improvement here):\n" + flagged_preview + "\n\n"
    prompt += (
        "Guidelines:\n"
        "- Start with 2-3 strengths observed.\n"
        "- Then list 5-8 prioritized, specific improvements (bullets), referencing examples when helpful.\n"
        "- Cover: reducing fillers, fixing disfluencies, pacing, pausing, emphasis, and structure.\n"
        # "- Include micro-practice drills (short exercises) and a 1-week practice plan.\n"
        "- Keep the tone supportive and concrete.\n"
    )

    response = model.generate_content(prompt)
    return getattr(response, "text", str(response))


#--------------------------------Test--------------------------------
if __name__ == "__main__":
    json_path = "interview_analysis.json"
    question = "Former Trump Officials Slam Trump's Tariffs on India"
    feedback = get_feedback(json_path, question)
    print(feedback)