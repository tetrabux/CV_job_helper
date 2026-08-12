import re
from . import embedder
from . import chunker
from . import llm
from . import prompts

SEMANTIC_THRESHOLD = 0.6


def extract_job_skills(job_text):
    raw = llm.ask(prompts.EXTRACT_SKILLS.format(job=job_text))
    skills = []
    for line in raw.splitlines():
        clean = line.strip().lstrip("-*0123456789. ").strip().lower()
        if clean and clean not in skills:
            skills.append(clean)
    return skills


def skill_in_cv(skill, cv_text):
    pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, cv_text.lower()) is not None


def skill_coverage(skills, cv_text):
    if not skills:
        return 0.0, [], []

    chunks = chunker.chunk_text(cv_text) or [cv_text]
    chunk_vecs = embedder.embed(chunks)
    skill_vecs = embedder.embed(skills)

    present, missing = [], []
    for skill, vec in zip(skills, skill_vecs):
        best = float((chunk_vecs @ vec).max())
        if skill_in_cv(skill, cv_text) or best >= SEMANTIC_THRESHOLD:
            present.append(skill)
        else:
            missing.append(skill)
    return len(present) / len(skills), present, missing
