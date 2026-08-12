from . import embedder
from . import skills as skills_mod

SEMANTIC_WEIGHT = 0.5
SKILL_WEIGHT = 0.5


def match_cv(cv_text, job_text, job_skills):
    cv_vec = embedder.embed_one(cv_text)
    job_vec = embedder.embed_one(job_text)
    semantic = (embedder.cosine(cv_vec, job_vec) + 1) / 2

    coverage, present, missing = skills_mod.skill_coverage(job_skills, cv_text)
    final = SEMANTIC_WEIGHT * semantic + SKILL_WEIGHT * coverage

    return {
        "semantic": round(semantic, 3),
        "skill_coverage": round(coverage, 3),
        "score": round(final, 3),
        "present_skills": present,
        "missing_skills": missing,
    }


def rank_cvs(cvs, job_text, job_skills):
    results = []
    for name, text in cvs.items():
        r = match_cv(text, job_text, job_skills)
        r["name"] = name
        results.append(r)
    results.sort(key=lambda r: r["score"], reverse=True)
    return results
