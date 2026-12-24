// Chapter 10: BPE tokenization demonstration (JavaScript version).
//
// Same output as demo.py, but the cl100k_base vocabulary ships inside the
// js-tiktoken package, so nothing is downloaded when the script runs.
// Use this one if demo.py cannot reach the internet to fetch its vocabulary.
//
// Run:
//     npm install
//     node demo.mjs

import { getEncoding } from "js-tiktoken";

// cl100k_base is the GPT-4-class vocabulary used in the book's example.
const enc = getEncoding("cl100k_base");

// The exact example and output printed in Chapter 10.
const BOOK_SENTENCE = "The animal didn't cross the street because it was too tired";
const BOOK_OUTPUT = [791, 10065, 3287, 956, 5425, 279, 8761, 1606, 433, 574, 2288, 19781];

function inspect(text) {
  const ids = enc.encode(text);
  const pieces = ids.map((i) => enc.decode([i]));
  console.log(`  text:    ${JSON.stringify(text)}`);
  console.log(`  ids:     [${ids.join(", ")}]`);
  console.log(`  pieces:  ${JSON.stringify(pieces)}`);
  console.log(`  tokens:  ${ids.length}\n`);
}

function checkBookExample() {
  const ids = enc.encode(BOOK_SENTENCE);
  const same =
    ids.length === BOOK_OUTPUT.length && ids.every((v, k) => v === BOOK_OUTPUT[k])
      ? "yes"
      : "no (tokenizer version differs)";
  console.log("Book example (Chapter 10):");
  console.log(`  ids:     [${ids.join(", ")}]`);
  console.log(`  tokens:  ${ids.length}   matches the book: ${same}\n`);
}

checkBookExample();
inspect(BOOK_SENTENCE);
inspect("didn't"); // contraction: 'didn' + ''t', two tokens
inspect("tokenization"); // the book's example: "token" + "ization"
inspect("unbelievable");
inspect("Kaizala"); // a rarer word splits into smaller pieces
inspect("宽度"); // non-ASCII scripts often spread over more tokens
inspect("one hundred million"); // common phrasing merges efficiently
