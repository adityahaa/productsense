"""Small English corpus retrieval. Scores express text similarity, never confidence."""
import math
import re
from collections import Counter

STOP = set("""a an the i we you us our my your their they he she to of for in on is are as with
this that it be can from by so when user users and or if then please would could should must
shall will need needs want wants allow support system application app able should have has do does
not never no without add let like me ability currently""".split())
# Conservative surface aliases. These do not encode facts about any product.
ALIASES = dict(delete="remove", deleting="remove", deleted="remove", removes="remove",
               notifications="notification", alerts="notification", folders="folder",
               files="file", restoring="restore", recover="restore", recovering="restore",
               searching="search", searches="search", queries="query", shares="share",
               sharing="share", downloads="download", downloaded="download", exporting="export",
               passwords="password", accounts="account", invoices="invoice", emails="email",
               messages="message", records="record", filters="filter", archived="archive")
NEGATION = re.compile(r"\b(?:not|never|cannot|without)\b|n['’]t\b", re.I)
BOUNDARY = re.compile(r"[^.!?;\n]+[.!?;]*")
UNIT = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|minutes?|hours?|days?|weeks?|months?|mb|gb|kb|%)(?!\w)", re.I)


def terms(text):
    return {ALIASES.get(t, t) for t in re.findall(r"[^\W_]+", text.casefold()) if t not in STOP}


def quantities(text):
    return {(n, u.lower().rstrip("s") if u.lower() != "ms" else "millisecond") for n, u in UNIT.findall(text)}


class LocalIndex:
    def __init__(self, feedback):
        self.sources = {r["id"]: r.get("source_excerpt") or r["text"] for r in feedback}
        self.words = {key: terms(text) for key, text in self.sources.items()}
        document_frequency = Counter(t for bag in self.words.values() for t in bag)
        self.idf = {t: 1 + math.log((1 + len(feedback)) / (1 + n)) for t, n in document_frequency.items()}

    def similarity(self, a, b):
        def mass(words):
            return sum(self.idf.get(t, 1) ** 2 for t in sorted(words))
        return mass(a & b) / math.sqrt(mass(a) * mass(b)) if a and b else 0.

    def ranked(self, query):
        bag = terms(query)
        matches = []
        for key, text in self.sources.items():
            best = None
            for m in BOUNDARY.finditer(text):
                excerpt = m.group().strip()
                if not excerpt:
                    continue
                score = self.similarity(bag, terms(excerpt))
                start = m.start() + len(m.group()) - len(m.group().lstrip())
                if best is None or score > best["score"]:
                    best = dict(id=key, excerpt=excerpt, start=start, end=start+len(excerpt), score=score)
            if best and best["score"]:
                matches.append(best)
        return sorted(matches, key=lambda item: (-item["score"], item["id"]))

    def inspect(self, claim, cited):
        ranked = self.ranked(claim)
        by_id = {r["id"]: r for r in ranked}
        checks = []
        for key in dict.fromkeys(cited):
            hit = by_id.get(key)
            issues = []
            if hit:
                source = hit["excerpt"]
                shared = terms(claim) & terms(source)
                if len(shared) >= 2 and bool(NEGATION.search(claim)) != bool(NEGATION.search(source)):
                    issues.append("Different negation wording. Check whether both sentences describe the same action, actor and intent.")
                missing = quantities(claim) - quantities(self.sources[key])
                if missing:
                    issues.append("The cited text does not contain the same quantity and unit: " +
                                  ", ".join(f"{n} {u}" for n,u in sorted(missing)) + ". Check conversions, scope and PM constraints.")
            else:
                issues.append("No shared indexed terms. Read the source to check for a paraphrase or a misplaced citation.")
            checks.append(dict(id=key, match=hit, warnings=issues))
        alternative = next((r for r in ranked if r["id"] not in cited), None)
        if alternative and (not cited or all(alternative["score"] > by_id.get(k, {}).get("score",0) for k in cited)):
            candidate = alternative
        else:
            candidate = None
        return dict(citations=checks, alternative=candidate, status="Needs human review")


def suggested_groups(feedback):
    """Complete-link grouping prevents a single bridge report joining two unrelated groups."""
    index = LocalIndex(feedback)
    scores = {}
    for i, (left, a) in enumerate(index.words.items()):
        for right, b in list(index.words.items())[i+1:]:
            scores[frozenset((left,right))] = index.similarity(a,b) if len(a & b) >= 2 else 0.
    return complete_link(feedback, scores, .45)


def complete_link(feedback, scores, threshold):
    clusters = [[r["id"]] for r in sorted(feedback, key=lambda r: r["id"])]
    while True:
        candidates = [(min(scores[frozenset((a,b))] for a in left for b in right), i,j)
                      for i,left in enumerate(clusters) for j,right in enumerate(clusters[i+1:],i+1)]
        eligible = [(score,-i,-j) for score,i,j in candidates if score >= threshold]
        if not eligible:
            break
        _,i,j = max(eligible)
        clusters[-i].extend(clusters.pop(-j))
    return clusters
