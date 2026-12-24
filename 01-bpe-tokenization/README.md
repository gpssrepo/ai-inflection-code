# 01 — BPE Tokenization Demo (Chapter 10)

Shows what a model actually sees when you write "didn't": not one indivisible word
but subword slices (`didn` + `'t`), and how everyday sentence punctuation and
languages price differently in tokens.

## Run

Python, the version printed in the book:

```bash
pip install tiktoken
python demo.py
```

`tiktoken` downloads the `cl100k_base` vocabulary from OpenAI the first time it
runs, so it needs internet access once. If that download is blocked (a corporate
proxy, an offline machine), run the JavaScript version instead. Its vocabulary is
bundled in the npm package, so nothing is fetched at run time:

```bash
npm install
node demo.mjs
```

Both print the same token IDs, and both check the result against the book.

## What to notice

- The first block reproduces the exact example printed in Chapter 10
  (twelve token IDs) and tells you whether your tokenizer matches it
- `tokenization` splits into `token` + `ization`, as the chapter describes
- `didn't` splits into two tokens, not three
- Multi-byte scripts such as Chinese spend more tokens per character; a
  character can even split across tokens, which shows up as `�` in the pieces
- This is why long multilingual prompts cost more than they look

## Book reference

*AI Inflection*, Chapter 10, "Pre-Training at Scale": the section
"Tokenization: turning text into numbers" and its code example.
