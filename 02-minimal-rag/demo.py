"""
Chapter 13: the smallest useful RAG, made runnable (standard library only).

This file follows the answer(question, user) sketch in Chapter 13, step by step:

    1. index documents into chunks, carrying each document's access list (ACL)
       and whether it has been superseded
    2. embed the chunks (a toy term-frequency vector, so no API key is needed)
    3. retrieve the top k chunks, filtered by the user's permissions
    4. refuse when even the best match is weak (the 0.35 cutoff)
    5. answer only from the retrieved context, citing [n]

Two rules from the book are built in:

    * Permissions come from the identity system (here, a small stub),
      never from the model or the question, and are checked again
      before the answer is returned.
    * Superseded documents stay out of the index results by default,
      so an archived policy cannot quietly answer today's question.

In production, swap embed() for a real embedding model, rerank() for a
cross-encoder, and chat() for an LLM call. The structure stays the same.

Run:  python demo.py
"""
import math
import re
from collections import Counter

MIN_SCORE = 0.35   # the book's cutoff; tune it to your own scorer
TOP_K = 6

# --- The identity system (stub) -----------------------------------------------
# In a real system this is your directory or SSO provider. The model never
# supplies or edits these groups, and neither does the text of the question.
IDENTITY = {
    "alice": {"groups": {"all-staff"}},
    "farah": {"groups": {"all-staff", "finance"}},
}


def groups_for(user_id: str) -> set:
    return set(IDENTITY.get(user_id, {}).get("groups", set()))


# --- 1. A toy corpus standing in for your intranet ---------------------------
DOCS = [
    {"id": "travel-2024", "title": "Travel Policy (2024)", "acl": {"all-staff"},
     "superseded": False,
     "text": "Employees may claim premium-economy airfare for flights over 6 hours. "
             "The daily meal allowance is 55 dollars. Business class requires CFO approval."},
    {"id": "travel-2019", "title": "Travel Policy (2019)", "acl": {"all-staff"},
     "superseded": True,
     "text": "Employees may claim economy airfare for domestic travel. "
             "The daily meal allowance is 40 dollars. Business class requires VP approval."},
    {"id": "travel-2014", "title": "Travel Policy (archived 2014)", "acl": {"all-staff"},
     "superseded": True,
     "text": "The daily meal allowance is 25 dollars."},
    {"id": "comp-bands-2024", "title": "Executive Compensation Bands (2024)",
     "acl": {"finance"}, "superseded": False,
     "text": "Executive compensation bands for 2024 range from band E1 to band E4. "
             "Band E4 is reviewed by the board each year."},
]

STOP = {"a", "an", "the", "is", "are", "of", "for", "to", "what", "who", "which",
        "and", "or", "in", "on", "by", "each", "may", "be", "from", "over", "our"}


def tokens(text: str) -> list:
    return [t for t in re.findall(r"[a-z0-9']+", text.lower()) if t not in STOP]


def chunk(text: str, size: int = 40, overlap: int = 10):
    """Split text into overlapping word windows so a sentence is not cut in half."""
    words = text.split()
    for i in range(0, max(len(words) - overlap, 1), size - overlap):
        yield " ".join(words[i:i + size])


# --- 2. Toy embedding: a normalized term-frequency vector --------------------
def embed(text: str) -> dict:
    counts = Counter(tokens(text))
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    return {t: c / norm for t, c in counts.items()}


def cosine(a: dict, b: dict) -> float:
    return sum(a[t] * b[t] for t in set(a) & set(b))


# --- 3. The vector store, with ACLs and freshness carried as metadata --------
class VectorStore:
    def __init__(self):
        self.rows = []

    def add(self, doc: dict):
        for j, text in enumerate(chunk(doc["text"])):
            self.rows.append({"cid": f"{doc['id']}#{j}", "title": doc["title"],
                              "text": text, "vec": embed(text), "acl": doc["acl"],
                              "superseded": doc["superseded"]})

    def search(self, q_vec: dict, k: int, acl: set, include_superseded: bool = False):
        allowed = [r for r in self.rows
                   if r["acl"] & acl and (include_superseded or not r["superseded"])]
        scored = [{**r, "score": cosine(q_vec, r["vec"])} for r in allowed]
        return sorted(scored, key=lambda r: r["score"], reverse=True)[:k]


def rerank(question: str, hits: list) -> list:
    """Placeholder for a cross-encoder reranker. Optional, as in the book."""
    return hits


# --- 5. Generation: a rule-based stand-in for the LLM ------------------------
def chat(question: str, hits: list) -> str:
    """Answer ONLY from the given context, citing [n].

    A real LLM would compose the answer. This stand-in quotes the single
    best-matching sentence, which is enough to show the contract.
    """
    q = set(tokens(question))
    best = None
    for n, h in enumerate(hits, 1):
        for sentence in re.split(r"(?<=\.)\s+", h["text"]):
            overlap = len(q & set(tokens(sentence)))
            if best is None or overlap > best[0]:
                best = (overlap, sentence, n)
    return f"{best[1]} [{best[2]}]"


def answer(question: str, user_id: str, store: VectorStore) -> str:
    acl = groups_for(user_id)                      # from the identity system
    q_vec = embed(question)
    hits = store.search(q_vec, k=TOP_K, acl=acl)
    hits = rerank(question, hits)                  # optional
    if not hits or hits[0]["score"] < MIN_SCORE:
        return "Not in the policy documents."
    # Check permissions again before acting on the results.
    hits = [h for h in hits if h["acl"] & groups_for(user_id)]
    if not hits:
        return "Not in the policy documents."
    return chat(question, hits)


if __name__ == "__main__":
    store = VectorStore()
    for d in DOCS:
        store.add(d)

    print("1. A normal question, answered from the current policy:")
    q = "What is the daily meal allowance?"
    print(f"   alice: {q}\n   -> {answer(q, 'alice', store)}\n")

    print("2. A question the documents cannot answer is refused, not guessed:")
    q = "Who won the football match last night?"
    print(f"   alice: {q}\n   -> {answer(q, 'alice', store)}\n")

    print("3. Permissions decide what can be retrieved at all:")
    q = "What are the executive compensation bands?"
    print(f"   alice (all-staff): {q}\n   -> {answer(q, 'alice', store)}")
    print(f"   farah (finance):   {q}\n   -> {answer(q, 'farah', store)}\n")

    print("4. Why freshness filtering matters: with it switched off, superseded")
    print("   policies compete with the current one for the same question.")
    q_vec = embed("What is the daily meal allowance?")
    for h in store.search(q_vec, k=3, acl={"all-staff"}, include_superseded=True):
        tag = "superseded" if h["superseded"] else "current"
        print(f"   {h['score']:.2f}  {h['title']:<30} ({tag})")
