# 02 — Minimal RAG Pipeline (Chapter 13)

A runnable version of the `answer(question, user)` sketch in Chapter 13: chunk,
embed, retrieve with permissions, refuse below the 0.35 cutoff, and answer only
from the retrieved context with citations. It uses a toy term-frequency
embedding so it runs offline with the standard library alone.

## Run

```bash
python demo.py   # standard library only
```

## What to notice

1. **Grounded answers cite their source.** The meal-allowance question is
   answered from the current 2024 policy and cites `[1]`.
2. **Weak matches are refused, not guessed.** A question the documents cannot
   answer returns "Not in the policy documents." That is the 0.35 cutoff at work.
   Tune it to your own scorer; a real embedding model scores on a different scale.
3. **Permissions come from the identity system.** Alice (all staff) and Farah
   (finance) ask the same question about compensation bands. Only Farah's
   search can see the finance document. The groups come from a stub identity
   system, never from the model or the question, and are checked again before
   the answer is returned.
4. **Freshness filtering matters.** With it switched off, the archived 2014
   policy outranks the current one for the same question. Superseded documents
   are therefore excluded by default.

In production, swap `embed()` for a real embedding model, `rerank()` for a
cross-encoder and `chat()` for an LLM call. The structure stays the same.

## Book reference

*AI Inflection*, Chapter 13, "Why LLMs Need Memory (RAG)": the code example
"the smallest useful RAG" and the section "Inside the vector store".
