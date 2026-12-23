"""Measure skill mentions in job advertisements using transparent rules."""
import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from dashboard import render

ALIASES = {
    "Python": r"python(?:3)?", "SQL": r"sql", "PyTorch": r"pytorch",
    "TensorFlow": r"tensor[ -]?flow", "Git": r"git", "Docker": r"docker",
    "Kubernetes": r"kubernetes|k8s", "AWS": r"aws|amazon web services",
    "Azure": r"azure", "GCP": r"gcp|google cloud(?: platform)?",
    "scikit-learn": r"scikit[ -]learn|sklearn", "pandas": r"pandas",
    "FastAPI": r"fastapi", "Spark": r"(?:py)?spark", "C++": r"c\+\+",
    "RAG": r"rag|retrieval[ -]augmented generation",
    "LLM": r"llms?|large language models?", "NLP": r"nlp|natural language processing",
}
RULES = {name: re.compile(rf"(?<!\w)(?:{expr})(?!\w)", re.I)
         for name, expr in ALIASES.items()}


@dataclass(frozen=True)
class Job:
    key: str
    title: str
    description: str


def load_rows(source):
    if source.startswith("https://"):
        with urlopen(source, timeout=15) as response:
            data = response.read(10_000_001)
        if len(data) > 10_000_000:
            raise ValueError("API response exceeds 10 MB")
        return unpack(json.loads(data.decode("utf-8-sig")))
    path = Path(source)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            return list(csv.DictReader(stream, strict=True))
        return unpack(json.load(stream))


def unpack(data):
    rows = data.get("jobs") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array or an object with a jobs array")
    return rows


def clean(rows):
    unique = {}
    invalid = duplicates = 0
    for row in rows:
        if not isinstance(row, dict):
            invalid += 1
            continue
        fields = [row.get(k) for k in ("title", "description")]
        key = row.get("id")
        if (type(key) not in (int, str) or not str(key).strip()
                or not all(isinstance(v, str) and v.strip() for v in fields)):
            invalid += 1
            continue
        job = Job(str(key).strip(), *(v.strip() for v in fields))
        if job.key in unique:
            duplicates += 1
        else:
            unique[job.key] = job
    return list(unique.values()), invalid, duplicates


def extract(text):
    return {name for name, rule in RULES.items() if rule.search(text)}


def analyze(jobs, known):
    groups = {"All": [], "AI Engineer": [], "ML Engineer": [], "Junior": []}
    for job in jobs:
        skills = extract(f"{job.title} {job.description}")
        groups["All"].append(skills)
        if re.search(r"\b(?:ai|artificial intelligence)\s+engineers?\b", job.title, re.I):
            groups["AI Engineer"].append(skills)
        if re.search(r"\b(?:ml|machine learning)\s+engineers?\b", job.title, re.I):
            groups["ML Engineer"].append(skills)
        if re.search(r"\b(?:junior|jr|entry[ -]level|graduate)\b", job.title, re.I):
            groups["Junior"].append(skills)

    result = {}
    for label, postings in groups.items():
        counts = Counter(skill for skills in postings for skill in skills)
        ranking = sorted(counts, key=lambda s: (-counts[s], s))
        result[label] = {
            "n": len(postings),
            "skills": [{"skill": s, "count": counts[s],
                        "percent": round(100 * counts[s] / len(postings), 1),
                        "known": s in known} for s in ranking],
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="data/demo.csv")
    parser.add_argument("--know", default="", help="Comma-separated skills, e.g. Python,SQL")
    parser.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args()
    try:
        known = set()
        for item in filter(None, map(str.strip, args.know.split(","))):
            matches = {s for s, rule in RULES.items() if rule.fullmatch(item)}
            if not matches:
                raise ValueError(f"Unknown skill: {item}. Choose from {', '.join(RULES)}")
            known.update(matches)
        rows = load_rows(args.source)
        jobs, invalid, duplicates = clean(rows)
        if not jobs:
            raise ValueError("No usable jobs. Check id, title and description.")
        source = (urlsplit(args.source).hostname if args.source.startswith("https://")
                  else Path(args.source).name)
        report = dict(source=source, input_rows=len(rows), invalid=invalid,
                      duplicates=duplicates, known=sorted(known), groups=analyze(jobs, known))
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "index.html").write_text(render(report), encoding="utf-8")
        (args.out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        with (args.out / "skills.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["group", "jobs", "skill", "count", "percent", "known"])
            for label, group in report["groups"].items():
                for row in group["skills"]:
                    writer.writerow([label, group["n"], row["skill"], row["count"],
                                     row["percent"], row["known"]])
        print(f"{len(jobs)} jobs | {duplicates} duplicates | {invalid} invalid")
        print((args.out / "index.html").resolve())
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
