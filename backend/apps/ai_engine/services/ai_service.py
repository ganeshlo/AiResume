"""Public façade for AI engine — the ONLY entrypoint other apps should use.

`FAKE_MODE` (settings.AI_ENGINE["FAKE_MODE"]) returns deterministic canned
output so the platform stays usable on dev machines without a GEMINI_API_KEY
or the heavy ML dependencies.
"""
from __future__ import annotations

from pathlib import Path

from django.conf import settings


def _fake_mode() -> bool:
    return bool(settings.AI_ENGINE.get("FAKE_MODE"))


def generate_resume_feedback(*, resume_id: str, target_role: str | None = None) -> dict:
    if _fake_mode():
        return {
            "overall_score": 78,
            "strengths": [
                "Clear chronological work history with quantified impact.",
                "Strong technical keywords for the target role.",
            ],
            "weaknesses": [
                "Consider adding a concise professional summary at the top.",
                "Bullet points could lead with action verbs.",
            ],
            "missing_keywords": ["docker", "ci/cd", "system design"],
            "suggestions": [
                "Trim resume to one page if you have <8 years of experience.",
                "Add links to GitHub / portfolio projects.",
            ],
            "target_role": target_role,
            "_fake": True,
        }
    from ..pipelines.feedback_pipeline import generate_feedback as _generate_feedback
    return _generate_feedback(resume_id=resume_id, target_role=target_role)


def generate_jd(*, title: str, seniority: str = "Mid",
                must_have: list[str] | None = None,
                nice_to_have: list[str] | None = None,
                location: str = "Remote",
                employment_type: str = "FULL_TIME",
                company_name: str = "") -> dict:
    """Generate a job description.  Returns the JSON contract from
    prompts/jd_generation.md.  Uses FAKE_MODE for offline dev."""
    must_have    = must_have    or []
    nice_to_have = nice_to_have or []

    if _fake_mode():
        return {
            "title": title,
            "summary": (
                f"{company_name or 'Our team'} is hiring a {seniority} {title} "
                f"for a {employment_type.replace('_', ' ').lower()} role "
                f"({location}). You will own meaningful problems end-to-end, "
                "collaborate with cross-functional partners, and ship customer "
                "value continuously."
            ),
            "responsibilities": [
                f"Design, build, and ship features as a {seniority} {title}.",
                "Collaborate with PM, design, and other engineers on roadmap.",
                "Write maintainable, well-tested code and review peer PRs.",
                "Help drive technical decisions and mentor junior teammates.",
                "Participate in on-call rotations and incident reviews.",
            ],
            "requirements": {
                "must_have": must_have or [
                    f"Hands-on experience as a {title}.",
                    "Strong communication and collaboration skills.",
                    "Comfort with modern web/backend stacks.",
                ],
                "nice_to_have": nice_to_have or [
                    "Open-source contributions.",
                    "Experience working in agile teams.",
                ],
            },
            "benefits": [
                "Competitive salary & equity.",
                "Flexible / hybrid work.",
                "Generous learning & wellness budgets.",
                "Inclusive, supportive culture.",
            ],
            "tone_score": 82,
            "bias_warnings": [],
            "_fake": True,
        }

    # Real Gemini call
    from ..clients.gemini_client import GeminiClient
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "jd_generation.md"
    prompt = prompt_path.read_text(encoding="utf-8")
    user_content = (
        f"Title: {title}\nSeniority: {seniority}\nLocation: {location}\n"
        f"Employment type: {employment_type}\nCompany: {company_name}\n"
        f"Must-have skills: {', '.join(must_have)}\n"
        f"Nice-to-have skills: {', '.join(nice_to_have)}"
    )
    return GeminiClient().generate_json(prompt=prompt, user_content=user_content)


# Tones the cover-letter generator understands.
COVER_LETTER_TONES = ("professional", "enthusiastic", "formal", "conversational")


def generate_cover_letter(*, job_title: str, company_name: str = "",
                          job_description: str = "",
                          candidate_name: str = "",
                          candidate_summary: str = "",
                          candidate_skills: list[str] | None = None,
                          tone: str = "professional") -> dict:
    """Draft a tailored cover letter.

    Returns ``{"cover_letter": str, "tone": str, "_fake": bool}``.
    Uses FAKE_MODE for offline dev so the SPA works without a Gemini key.
    """
    skills = [s for s in (candidate_skills or []) if s][:8]
    tone = tone if tone in COVER_LETTER_TONES else "professional"
    company = company_name or "your company"
    name = candidate_name.strip()

    if _fake_mode():
        opener = {
            "professional":   f"I am writing to express my strong interest in the {job_title} role at {company}.",
            "enthusiastic":   f"I was thrilled to discover the {job_title} opening at {company} — it is exactly the kind of challenge I have been looking for.",
            "formal":         f"I wish to formally apply for the position of {job_title} at {company}.",
            "conversational": f"When I came across the {job_title} role at {company}, I knew I had to reach out.",
        }[tone]

        summary_line = (
            f" {candidate_summary.strip()}"
            if candidate_summary.strip()
            else " Over the course of my career I have consistently delivered measurable impact and grown alongside the teams I work with."
        )
        skills_line = (
            f" My background spans {', '.join(skills[:-1])}, and {skills[-1]}, "
            "which map directly to what this role demands."
            if len(skills) > 1
            else (f" My experience with {skills[0]} is directly relevant to this role." if skills else "")
        )
        body = (
            f"{summary_line}{skills_line} I take pride in shipping reliable work, "
            "collaborating openly across functions, and continuously raising the bar "
            "for quality and craft."
        )
        fit = (
            f"What draws me to {company} specifically is the opportunity to contribute "
            f"to meaningful problems as a {job_title}. I am confident that my skills and "
            "drive would let me add value from day one while continuing to learn and grow."
        )
        closing = (
            "Thank you for considering my application. I would welcome the chance to "
            "discuss how I can help your team succeed."
        )
        signoff = f"\n\nSincerely,\n{name}" if name else "\n\nSincerely,"
        letter = f"{opener}{body}\n\n{fit}\n\n{closing}{signoff}"
        return {"cover_letter": letter, "tone": tone, "_fake": True}

    # Real Gemini call
    from ..clients.gemini_client import GeminiClient
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "cover_letter.md"
    prompt = f"{prompt_path.read_text(encoding='utf-8')}\n\nTONE: {tone}"
    user_content = (
        f"Job title: {job_title}\n"
        f"Company: {company}\n"
        f"Candidate name: {name or 'the candidate'}\n"
        f"Candidate summary: {candidate_summary or 'N/A'}\n"
        f"Candidate skills: {', '.join(skills) or 'N/A'}\n\n"
        f"Job description:\n{job_description[:4000] or 'N/A'}"
    )
    letter = GeminiClient().generate_text(prompt=prompt, user_content=user_content)
    return {"cover_letter": letter, "tone": tone, "_fake": False}


# ── In-app assistant chatbot ─────────────────────────────────────
# Keyword → canned reply routing for offline FAKE_MODE. Each entry is
# (keywords, student_reply, recruiter_reply). The first match wins.
_CHAT_INTENTS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("resume", "cv", "résumé"),
        "To work on your résumé, open **Resumes** in the sidebar. You can upload "
        "a PDF/DOCX or build one in the editor, then click **Get AI feedback** to "
        "see a score plus concrete suggestions. Want tips on what makes a strong "
        "résumé?",
        "Candidate résumés appear in each application — open **Candidates**, click "
        "a candidate, and you'll see their résumé preview and match breakdown right "
        "in the detail panel.",
    ),
    (
        ("cover letter", "cover-letter"),
        "When you apply from a job's page, click **Apply now** and use **Generate "
        "with AI** to draft a tailored cover letter — pick a tone, edit it, then "
        "submit. Would you like advice on what to include?",
        "Candidates can attach a cover letter when applying; you'll find it in the "
        "candidate detail panel under **Cover letter**.",
    ),
    (
        ("apply", "application", "applied"),
        "To apply, open a job and click **Apply now**. You can add a cover letter "
        "(or generate one with AI). Track everything under **Applications**, where "
        "you'll see each stage from Applied to Hired.",
        "Track incoming applications in the **Candidates** pipeline. Drag-free "
        "stage buttons let you move people through Screening, Shortlisted, "
        "Interview, Offer, and Hired.",
    ),
    (
        ("interview", "schedule"),
        "Scheduled interviews show up under **Interviews** in your sidebar, with "
        "the date, mode, and a join link when provided. You'll also get a "
        "notification the moment a recruiter books one.",
        "Open a candidate in the **Candidates** pipeline and use the **Interviews** "
        "card to schedule a round — set the time, duration, mode, and meeting link. "
        "The candidate is notified automatically.",
    ),
    (
        ("alert", "saved", "bookmark"),
        "Use **Saved jobs** to bookmark roles for later, and **Job alerts** to get "
        "notified when new jobs match your keywords, location, or skills.",
        "Job alerts and saved jobs are candidate-facing features. To attract more "
        "applicants, make sure your postings have clear titles and required skills.",
    ),
    (
        ("match", "recommend", "recommendation"),
        "Check **Explore jobs** for roles recommended to you based on your résumé "
        "and skills — the better your profile and résumé, the sharper the matches.",
        "Open **Find matches** to see ranked candidates for any job, with a match "
        "score and a breakdown across skills, experience, education, and location.",
    ),
    (
        ("notification", "setting", "preference", "email"),
        "Manage how we reach you under **Settings** — toggle in-app and email "
        "notifications and mute specific categories you don't care about.",
        "Manage your notification channels and category mutes under **Settings** in "
        "the sidebar.",
    ),
    (
        ("job", "role", "position", "vacancy"),
        "Browse roles under **Internal jobs** or **Explore jobs**. Open any job to "
        "see the full description, save it, set an alert, or apply.",
        "Post a new role under **Post a Job** — you can even auto-draft the "
        "description with AI. Manage everything under **My Jobs**.",
    ),
    (
        ("hello", "hi", "hey", "help", "what can you"),
        "Hi! I'm your SmartHire assistant. I can help you polish your résumé, find "
        "and apply to jobs, draft cover letters, set job alerts, and prep for "
        "interviews. What would you like to do?",
        "Hi! I'm your SmartHire assistant. I can help you post jobs, find matching "
        "candidates, manage your pipeline, and schedule interviews. How can I help?",
    ),
    (
        ("thank", "thanks", "great", "awesome"),
        "You're welcome — good luck with your search! 🎯",
        "Happy to help — good luck with your hiring! 🎯",
    ),
]


def _fake_chat_reply(message: str, user_role: str | None) -> str:
    text = (message or "").lower()
    is_recruiter = (user_role or "").upper() == "RECRUITER"
    for keywords, student_reply, recruiter_reply in _CHAT_INTENTS:
        if any(k in text for k in keywords):
            return recruiter_reply if is_recruiter else student_reply
    return (
        "I'm here to help with résumés, job search, applications, cover letters, "
        "interviews, and using SmartHire. Could you tell me a bit more about what "
        "you're trying to do?"
    )


def generate_chat_reply(*, messages: list[dict], user_role: str | None = None) -> dict:
    """Conversational assistant for the floating in-app chatbot.

    ``messages`` is a list of ``{"role": "user"|"assistant", "content": str}``.
    Returns ``{"reply": str, "_fake": bool}``. Uses FAKE_MODE for offline dev.
    """
    last_user = ""
    for m in reversed(messages or []):
        if m.get("role") == "user" and m.get("content"):
            last_user = str(m["content"])
            break

    if _fake_mode():
        return {"reply": _fake_chat_reply(last_user, user_role), "_fake": True}

    # Real Gemini call — feed the recent transcript as context.
    from ..clients.gemini_client import GeminiClient
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "assistant_chat.md"
    prompt = prompt_path.read_text(encoding="utf-8")
    if user_role:
        prompt = f"{prompt}\n\nCURRENT USER ROLE: {user_role}"

    recent = (messages or [])[-10:]
    transcript = "\n".join(
        f"{('User' if m.get('role') == 'user' else 'Assistant')}: {m.get('content', '')}"
        for m in recent
        if m.get("content")
    )
    reply = GeminiClient().generate_text(prompt=prompt, user_content=transcript)
    return {"reply": reply, "_fake": False}


def process_resume(resume_id: str) -> None:
    if _fake_mode():
        return
    from ..pipelines.resume_pipeline import process_resume as _process_resume
    _process_resume(resume_id)


def embed_resume(resume_id: str) -> None:
    if _fake_mode():
        return
    from ..pipelines.resume_pipeline import embed_resume as _embed_resume
    _embed_resume(resume_id)


def embed_job(job_id: str) -> None:
    if _fake_mode():
        return
    from ..pipelines.job_pipeline import embed_job as _embed_job
    _embed_job(job_id)
