import os
from . import loader
from . import chunker
from . import retriever
from . import matcher
from . import ats
from . import skills as skills_mod
from . import guardrails
from . import vision
from . import llm
from . import prompts


class Helper:
    def __init__(self, resumes_dir="resumes", jobs_dir="jobs"):
        self.cv_paths, self.skipped_cvs = loader.list_files(
            resumes_dir, loader.CV_EXTS
        )
        self.cvs, _ = loader.load_folder(resumes_dir, loader.CV_EXTS)
        self.jobs, self.skipped_jobs = loader.load_folder(
            jobs_dir, loader.JOB_EXTS
        )
        self.recovered = {}
        self.low_text = []
        self._recover_low_text()

    def _recover_low_text(self):
        for name, path in self.cv_paths.items():
            if not path.lower().endswith(".pdf"):
                continue
            text = self.cvs.get(name, "")
            if not vision.is_low_text(text):
                continue
            if not os.environ.get("OPENROUTER_API_KEY"):
                self.low_text.append(name)
                continue
            parsed = vision.parse_pdf(path)
            if len(parsed.split()) > len(text.split()):
                self.cvs[name] = parsed
                self.recovered[name] = len(parsed.split())
            else:
                self.low_text.append(name)

    def job_names(self):
        return list(self.jobs.keys())

    def cv_names(self):
        return list(self.cvs.keys())

    def analyze(self, job_name, job_skills=None):
        job_text = self.jobs[job_name]
        job_guard = guardrails.check(job_text)
        if job_skills is None:
            print(f"  Extracting required skills (LLM call)...", flush=True)
            job_skills = skills_mod.extract_job_skills(job_guard["clean_text"])
        print(f"  Matching {len(self.cvs)} CVs against {len(job_skills)} skills...")
        ranking = matcher.rank_cvs(self.cvs, job_text, job_skills)
        ats_results = {
            name: ats.check_ats(text, job_skills)
            for name, text in self.cvs.items()
        }
        injection = {
            name: guardrails.scan(text) for name, text in self.cvs.items()
        }
        return {
            "job_name": job_name,
            "job_text": job_text,
            "job_skills": job_skills,
            "ranking": ranking,
            "ats": ats_results,
            "injection": injection,
            "job_injection": job_guard["findings"],
            "recovered": dict(self.recovered),
            "low_text": list(self.low_text),
            "best_cv": ranking[0]["name"] if ranking else None,
        }

    def analyze_all(self, worth_threshold=0.45):
        names = list(self.jobs)
        total = len(names)
        jobs = []
        for i, job_name in enumerate(names, 1):
            print(f"\n[{i}/{total}] {job_name}")
            a = self.analyze(job_name)
            top = a["ranking"][0] if a["ranking"] else None
            a["worth_applying"] = bool(top and top["score"] >= worth_threshold)
            print(f"  Best CV: {top['name'] if top else 'none'} "
                  f"(score {top['score'] if top else 0})")
            jobs.append(a)
        jobs.sort(
            key=lambda a: a["ranking"][0]["score"] if a["ranking"] else 0,
            reverse=True,
        )
        return jobs

    def _context(self, text, query, label, top_k=4):
        clean = guardrails.check(text)["clean_text"]
        index = retriever.HybridRetriever(chunker.chunk_text(clean))
        hits = index.search(query, top_k=top_k)
        joined = "\n---\n".join(h[0] for h in hits)
        return guardrails.wrap_untrusted(label, joined)

    def missing_skills(self, analysis, cv_name):
        cv_text = self.cvs[cv_name]
        cv_context = self._context(
            cv_text, analysis["job_name"] + " required skills", "CV"
        )
        prompt = prompts.MISSING_SKILLS.format(
            skills="\n".join(analysis["job_skills"]),
            cv_context=cv_context,
        )
        print("Asking the model to explain the missing skills...", flush=True)
        return llm.ask(prompt, system=prompts.SYSTEM)

    def interview_prep(self, analysis, cv_name):
        cv_text = self.cvs[cv_name]
        job_context = self._context(
            analysis["job_text"], "responsibilities and requirements", "JOB"
        )
        cv_context = self._context(cv_text, analysis["job_text"][:400], "CV")
        prompt = prompts.INTERVIEW_PREP.format(
            job_context=job_context,
            cv_context=cv_context,
        )
        print("Asking the model for interview prep...", flush=True)
        return llm.ask(prompt, system=prompts.SYSTEM)

    def ask_question(self, analysis, cv_name, question):
        cv_text = self.cvs[cv_name]
        job_context = self._context(analysis["job_text"], question, "JOB")
        cv_context = self._context(cv_text, question, "CV")
        prompt = prompts.FREE_QUESTION.format(
            job_context=job_context,
            cv_context=cv_context,
            question=question,
        )
        print("Asking the model...", flush=True)
        return llm.ask(prompt, system=prompts.SYSTEM)
