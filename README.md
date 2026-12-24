# AI Inflection — Companion Code and Sources

Runnable examples, figures and the full source list for the book
**AI Inflection: From Transformers to the Intelligence Era** by Ganesh Sundaram
(CHAAR, 2026).

| Example | Chapter | What it shows |
|---------|---------|---------------|
| [`01-bpe-tokenization/`](01-bpe-tokenization/) | 10 | How models see text: byte-pair encoding, including the exact example printed in the book |
| [`02-minimal-rag/`](02-minimal-rag/) | 13 | The smallest useful RAG pipeline, with permissions, the 0.35 cutoff and freshness filtering |
| [`03-tool-schema/`](03-tool-schema/) | 14 | Guarded tool calls: the book's charge trace, strict schemas, roles, human approval and idempotency |

**[SOURCES.md](SOURCES.md)** lists every reference and note link from the book,
by chapter, and is kept up to date so a broken link never needs a new edition.

## Quick start

Requires Python 3.9 or later.

```bash
pip install -r requirements.txt   # tiktoken, used by example 01 only
python 01-bpe-tokenization/demo.py
python 02-minimal-rag/demo.py     # standard library only
python 03-tool-schema/demo.py     # standard library only
```

Example 01 downloads the `cl100k_base` vocabulary on first run, so it needs
internet access once. If that is blocked, `01-bpe-tokenization/demo.mjs` does the
same thing in Node.js with the vocabulary bundled (`npm install && node demo.mjs`).

## Repository layout

```
01-bpe-tokenization/   tokenization demo (Chapter 10)
02-minimal-rag/        runnable RAG loop (Chapter 13)
03-tool-schema/        guarded tool-call demo (Chapter 14)
diagrams/              Figures 3.1, 9.1, 13.1 and 14.1 as printed in the book
SOURCES.md             every source link in the book, by chapter
```

The figures are conceptual illustrations, not measured data. Captions:

- `fig03.png`: Figure 3.1. Self-attention in the original encoder: every word asks every other word for help and learns whom to trust.
- `fig09.png`: Figure 9.1. Loss versus compute over five orders of magnitude (illustrative).
- `fig13.png`: Figure 13.1. The model reads the library it is handed, then composes.
- `fig14.png`: Figure 14.1. Every call passes the policy ring; every result returns as data.

## Found a problem?

Open an issue for a broken link or a bug, or write to
ganeshauthor.aibooks@gmail.com.

## License

Code: MIT. It is illustrative; use it freely in learning and prototypes, and
harden it before production use. The figures are from the book and remain
© Ganesh Sundaram; they may be shared with attribution for teaching and review.
