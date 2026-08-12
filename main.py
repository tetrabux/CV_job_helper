import os
from src.helper import Helper


def choose(title, options):
    print("\n" + title)
    for i, name in enumerate(options, 1):
        print(f"  {i}. {name}")
    while True:
        raw = input("Pick a number: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print("Invalid choice.")


def print_ranking(analysis):
    print("\nJob skills detected:")
    print("  " + ", ".join(analysis["job_skills"]) or "  (none)")
    print("\nCV ranking (best first):")
    for r in analysis["ranking"]:
        print(f"\n  {r['name']}")
        print(f"    match score     : {r['score']}")
        print(f"    semantic match  : {r['semantic']}")
        print(f"    skill coverage  : {r['skill_coverage']}")
        if r["missing_skills"]:
            print(f"    missing skills  : {', '.join(r['missing_skills'])}")
        ats = analysis["ats"][r["name"]]
        if ats["flags"]:
            print(f"    ATS flags ({len(ats['flags'])}):")
            for flag in ats["flags"]:
                print(f"      - {flag}")
        else:
            print(f"    ATS flags       : none, looks ATS friendly")
        flags = analysis["injection"][r["name"]]
        if flags:
            print(f"    WARNING: possible prompt injection in CV text:")
            for f in flags:
                print(f"      ! {f}")
        if r["name"] in analysis["recovered"]:
            words = analysis["recovered"][r["name"]]
            print(f"    NOTE: low text extracted; recovered {words} words "
                  f"with vision model (likely image-based / not ATS friendly)")
        if r["name"] in analysis["low_text"]:
            print(f"    WARNING: almost no text extracted and no API key set, "
                  f"so this ranking is unreliable. Set OPENROUTER_API_KEY to "
                  f"recover the text with the vision model.")


def print_summary(all_jobs):
    print("\n" + "=" * 60)
    print("SUMMARY: best CV per job (best first)")
    print("=" * 60)
    for a in all_jobs:
        top = a["ranking"][0] if a["ranking"] else None
        if not top:
            continue
        if a["worth_applying"]:
            line = f"  {a['job_name']}"
            print(line)
            print(f"    best CV   : {top['name']} (score {top['score']})")
        else:
            print(f"  {a['job_name']}")
            print(f"    NOT WORTH APPLYING: best CV only scores "
                  f"{top['score']} ({top['name']})")


def main():
    helper = Helper()
    for name in helper.skipped_cvs:
        print(f"Skipping unsupported CV file (use PDF or DOCX): {name}")
    for name in helper.skipped_jobs:
        print(f"Skipping unsupported job file: {name}")
    for name in helper.low_text:
        print(f"WARNING: {name} has very little readable text (likely "
              f"image-based or not ATS friendly). Set OPENROUTER_API_KEY to "
              f"recover it with the vision model; otherwise it will score low.")
    if not helper.cv_names():
        print("No CVs found in resumes/. Add PDF or DOCX files.")
        return
    if not helper.job_names():
        print("No jobs found in jobs/. Add PDF or TXT files.")
        return

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("\nOPENROUTER_API_KEY is not set. Skill extraction and answers "
              "need it. Set it and run again.")
        return

    print("\nComparing every CV against every job...")
    all_jobs = helper.analyze_all()
    print_summary(all_jobs)

    labels = [
        f"{a['job_name']}" + ("" if a["worth_applying"] else "  [not worth]")
        for a in all_jobs
    ] + ["Quit"]

    menu = [
        "Explain missing skills",
        "Interview prep",
        "Ask a free question",
        "Switch CV for answers",
        "Back to job list",
    ]
    while True:
        chosen = choose("\nPick a job to explore:", labels)
        if chosen == "Quit":
            print("Bye.")
            return
        analysis = all_jobs[labels.index(chosen)]

        print(f"\nDetails for: {analysis['job_name']}")
        print_ranking(analysis)
        cv = analysis["best_cv"]
        print(f"\nBest matching CV: {cv}")

        while True:
            choice = choose(f"Using CV: {cv}", menu)
            if choice == "Explain missing skills":
                print("\n" + helper.missing_skills(analysis, cv))
            elif choice == "Interview prep":
                print("\n" + helper.interview_prep(analysis, cv))
            elif choice == "Ask a free question":
                q = input("\nYour question: ").strip()
                if q:
                    print("\n" + helper.ask_question(analysis, cv, q))
            elif choice == "Switch CV for answers":
                cv = choose("CVs:", helper.cv_names())
            else:
                break


if __name__ == "__main__":
    main()
