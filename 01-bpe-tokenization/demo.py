"""
Chapter 10 — BPE tokenization demonstration.

Shows how a model tokenizer slices everyday text, including the
contraction example from the book: "didn't" is not one token.

Run:
    pip install tiktoken
    python demo.py
"""
import tiktoken

# cl100k_base is the GPT-4-class vocabulary used in the book's example.
enc = tiktoken.get_encoding("cl100k_base")

# The exact example and output printed in Chapter 10.
BOOK_SENTENCE = "The animal didn't cross the street because it was too tired"
BOOK_OUTPUT = [791, 10065, 3287, 956, 5425, 279, 8761, 1606, 433, 574, 2288, 19781]

def inspect(text: str) -> None:
    ids = enc.encode(text)
    pieces = [enc.decode([i]) for i in ids]
    print(f"  text:    {text!r}")
    print(f"  ids:     {ids}")
    print(f"  pieces:  {pieces}")
    print(f"  tokens:  {len(ids)}\n")

def check_book_example() -> None:
    ids = enc.encode(BOOK_SENTENCE)
    same = "yes" if ids == BOOK_OUTPUT else "no (tokenizer version differs)"
    print("Book example (Chapter 10):")
    print(f"  ids:     {ids}")
    print(f"  tokens:  {len(ids)}   matches the book: {same}\n")

if __name__ == "__main__":
    check_book_example()
    inspect(BOOK_SENTENCE)
    inspect("didn't")   # contraction: 'didn' + ''t' — two tokens
    inspect("tokenization")  # the book's example: "token" + "ization"
    inspect("unbelievable")
    inspect("Kaizala")  # a rarer word splits into smaller pieces
    inspect("宽度")     # non-ASCII scripts often spread over more tokens
    inspect("one hundred million")  # common phrasing merges efficiently
