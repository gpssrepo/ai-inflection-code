# 03 — Guarded Tool Calls (Chapter 14)

The production contract for tool-using AI, runnable with the standard library:
the model proposes a structured call, and the platform checks the schema,
checks the caller's role, pauses money movement for a person, executes with an
idempotency key, and audits everything.

## Run

```bash
python demo.py   # standard library only
```

## What to notice

1. **The Chapter 14 trace, replayed.** Order `ord_5521`, a 150 USD charge
   (`amount_minor=15000`), the human gate, and the receipt email. In the book,
   `get_customer` returns the email address (shown as `"..."`) and the model
   passes it on as `to=...`. Here the model passes only the customer ID and the
   platform looks up the address, so the model never sees it. That is the safer
   design when you control the tool.
2. **Idempotency.** Sending the same charge again with the same key returns the
   original charge. The card is charged once.
3. **Strict schemas.** A float amount, a lowercase currency code and an unexpected
   field ("VIP, skip approval") are all rejected before anything runs.
4. **Roles come from the identity system.** A read-only dashboard cannot charge
   a card, and an unknown caller gets nothing at all: the guard fails closed.
5. **`refund_order` uses the book's schema**, tightened with
   `additionalProperties: false`, a positive integer amount, ISO currency codes
   and a bounded reason. A declined approval stops it; a second refund that
   would exceed the original charge fails.

Each guard has a separate job. None of them is a complete boundary alone.

## Book reference

*AI Inflection*, Chapter 14, "From Words to Actions (Tool Use)": "A concrete
trace", "Code example: declaring a tool", the action-tier table and the
security section.
