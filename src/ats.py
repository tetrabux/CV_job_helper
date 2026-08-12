import re

SECTIONS = ["experience", "education", "skills"]


def check_ats(cv_text, job_skills):
    low = cv_text.lower()
    flags = []
    checks = 5

    has_email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", cv_text) is not None
    has_phone = re.search(r"(\+?\d[\d\s().-]{7,}\d)", cv_text) is not None
    if not (has_email or has_phone):
        flags.append("No email or phone found. Add clear contact details.")

    found_sections = [s for s in SECTIONS if s in low]
    if len(found_sections) < 2:
        flags.append(
            "Missing standard sections. Use clear headings like "
            "Experience, Education, Skills."
        )

    if len(cv_text.split()) < 150:
        flags.append(
            "Very little text extracted. The file may be image-based or "
            "over-designed, which ATS parsers struggle with."
        )

    if job_skills:
        present = [s for s in job_skills if s.lower() in low]
        if len(present) / len(job_skills) < 0.4:
            flags.append(
                "Low keyword match with the job. Mirror the job's wording "
                "for skills you genuinely have."
            )

    if "|" in cv_text or "\t" in cv_text:
        flags.append(
            "Tables or columns detected. Prefer a simple single-column "
            "layout for ATS."
        )

    return {"flags": flags, "passed": checks - len(flags), "checks": checks}
