"""
Chapter 14: the guarded tool pattern, made runnable (standard library only).

The model proposes; the program disposes. Every proposed tool call passes
through the same checks before anything touches a system of record:

    1. schema     strict JSON Schema validation; unknown fields are rejected
    2. identity   the caller's role comes from the identity system, never from
                  the model, and anything not explicitly allowed is denied
    3. gate       money movement pauses for a human, unless policy exempts it
    4. execute    the action runs, with an idempotency key where money moves
    5. audit      every call is recorded, including the ones that were refused

The first scenario replays the concrete trace from Chapter 14 (order ord_5521,
150 USD). The others show each guard doing its separate job.

Run:  python demo.py
"""
import json
import re

# --- Tool declarations (JSON Schema) -----------------------------------------
# refund_order matches the book's "declaring a tool" example, tightened with
# the checks a production schema needs: no extra fields, a positive integer
# amount in minor units, ISO currency codes, and a bounded free-text reason.
ORDER_ID = {"type": "string", "pattern": r"^ord_[0-9]+$"}
CUSTOMER_ID = {"type": "string", "pattern": r"^cus_[0-9]+$"}
CURRENCY = {"type": "string", "pattern": r"^[A-Z]{3}$"}

TOOLS = {
    "get_customer": {
        "description": "Read-only: find the customer for an order.",
        "tier": "read",
        "input_schema": {"type": "object", "additionalProperties": False,
                         "properties": {"order_id": ORDER_ID},
                         "required": ["order_id"]},
    },
    "create_charge": {
        "description": "Charges a customer's card. Moves money.",
        "tier": "financial",
        "input_schema": {"type": "object", "additionalProperties": False,
                         "properties": {
                             "customer_id": CUSTOMER_ID,
                             "amount_minor": {"type": "integer", "minimum": 1},
                             "currency": CURRENCY,
                             "idempotency_key": {"type": "string", "maxLength": 64}},
                         "required": ["customer_id", "amount_minor", "currency",
                                      "idempotency_key"]},
    },
    "send_email": {
        "description": "Sends an email to a customer. The platform looks up the "
                       "address; the model never sees it.",
        "tier": "sensitive",
        "input_schema": {"type": "object", "additionalProperties": False,
                         "properties": {
                             "to_customer": CUSTOMER_ID,
                             "subject": {"type": "string", "maxLength": 120},
                             "body": {"type": "string", "maxLength": 2000}},
                         "required": ["to_customer", "subject", "body"]},
    },
    "refund_order": {
        "description": "Refunds an order. Moves money.",
        "tier": "financial",
        "input_schema": {"type": "object", "additionalProperties": False,
                         "properties": {
                             "order_id": ORDER_ID,
                             "amount_minor": {"type": "integer", "minimum": 1},
                             "currency": CURRENCY,
                             "reason": {"type": "string", "maxLength": 280}},
                         "required": ["order_id", "amount_minor", "currency", "reason"]},
    },
}

# --- Identity system (stub): roles and what each role may call ---------------
IDENTITY = {
    "support-agent-session": {"role": "agent"},
    "reporting-dashboard": {"role": "viewer"},
}
ROLE_ALLOWS = {
    "agent": {"get_customer", "create_charge", "send_email", "refund_order"},
    "viewer": {"get_customer"},
}

# --- Systems of record (stubs) ------------------------------------------------
ORDERS = {"ord_5521": {"customer_id": "cus_88231"}}
CUSTOMERS = {"cus_88231": {"email": "customer@example.com"}}
CHARGES = {}           # charge_id -> charge
IDEMPOTENCY = {}       # idempotency_key -> charge_id
REFUNDS = []
AUDIT = []
_next_ids = {"ch": 99311, "em": 2210, "re": 41007}


def new_id(prefix: str) -> str:
    n = _next_ids[prefix]
    _next_ids[prefix] += 1
    return f"{prefix}_{n}"


# --- 1. A small JSON Schema checker (the subset these tools use) --------------
TYPES = {"string": str, "integer": int, "number": (int, float), "object": dict}


def validate(args, schema) -> list:
    errors = []
    if not isinstance(args, dict):
        return ["arguments must be an object"]
    for name in schema.get("required", []):
        if name not in args:
            errors.append(f"missing required field '{name}'")
    props = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        for name in args:
            if name not in props:
                errors.append(f"unexpected field '{name}'")
    for name, value in args.items():
        spec = props.get(name)
        if spec is None:
            continue
        want = TYPES[spec["type"]]
        if isinstance(value, bool) or not isinstance(value, want):
            errors.append(f"'{name}' must be {spec['type']}")
            continue
        if "minimum" in spec and value < spec["minimum"]:
            errors.append(f"'{name}' must be at least {spec['minimum']}")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            errors.append(f"'{name}' is longer than {spec['maxLength']} characters")
        if "pattern" in spec and not re.fullmatch(spec["pattern"], value):
            errors.append(f"'{name}' does not match {spec['pattern']}")
    return errors


# --- 3. Policy: which calls pause for a person --------------------------------
def needs_human(tool: str, args: dict) -> bool:
    tier = TOOLS[tool]["tier"]
    if tier == "financial":
        return True
    if tier == "sensitive":
        # Policy exemption: a single-recipient receipt uses an approved template.
        return args.get("subject") != "Receipt"
    return False


# --- 4. The actions themselves -------------------------------------------------
def run(tool: str, args: dict) -> dict:
    if tool == "get_customer":
        order = ORDERS.get(args["order_id"])
        return {"customer_id": order["customer_id"]} if order else {"error": "order not found"}
    if tool == "create_charge":
        key = args["idempotency_key"]
        if key in IDEMPOTENCY:                      # a retry: no second charge
            return {"charge_id": IDEMPOTENCY[key], "status": "succeeded", "replayed": True}
        charge_id = new_id("ch")
        CHARGES[charge_id] = dict(args)
        IDEMPOTENCY[key] = charge_id
        return {"charge_id": charge_id, "status": "succeeded"}
    if tool == "send_email":
        if args["to_customer"] not in CUSTOMERS:
            return {"error": "unknown customer"}
        return {"email_id": new_id("em"), "status": "sent"}
    if tool == "refund_order":
        order = ORDERS.get(args["order_id"])
        charged = sum(c["amount_minor"] for c in CHARGES.values()
                      if order and c["customer_id"] == order["customer_id"]
                      and c["currency"] == args["currency"])
        refunded = sum(r["amount_minor"] for r in REFUNDS if r["order_id"] == args["order_id"])
        if args["amount_minor"] > charged - refunded:
            return {"error": "refund exceeds the amount charged"}
        REFUNDS.append(dict(args))
        return {"refund_id": new_id("re"), "status": "refunded"}
    return {"error": "no implementation"}


# --- The guard: every proposed call goes through here --------------------------
def dispatch(caller: str, tool: str, args: dict, approve=None, show=print) -> dict:
    entry = {"caller": caller, "tool": tool, "args": args}
    if tool not in TOOLS:
        AUDIT.append({**entry, "outcome": "rejected: unknown tool"})
        return {"error": "unknown tool"}
    errors = validate(args, TOOLS[tool]["input_schema"])
    if errors:
        AUDIT.append({**entry, "outcome": "rejected: schema"})
        return {"error": "schema", "details": errors}
    role = IDENTITY.get(caller, {}).get("role")          # from the identity system
    if role is None:                                       # fail closed
        AUDIT.append({**entry, "outcome": "denied: unknown caller"})
        return {"error": "caller not recognized by the identity system"}
    if tool not in ROLE_ALLOWS.get(role, set()):
        AUDIT.append({**entry, "outcome": "denied: role"})
        return {"error": f"role '{role}' may not call {tool}"}
    if needs_human(tool, args):
        decision = approve(tool, args) if approve else False
        show(f"Gate:  paused for human approval: {'approved' if decision else 'declined'}")
        if not decision:
            AUDIT.append({**entry, "outcome": "held: not approved"})
            return {"error": "not approved by a person"}
    result = run(tool, args)
    outcome = ("failed" if "error" in result else
               "replayed: no new charge" if result.get("replayed") else "executed")
    AUDIT.append({**entry, "outcome": outcome, "result": result})
    return result


def fmt_call(tool: str, args: dict) -> str:
    inner = ", ".join(f"{k}={json.dumps(v)}" for k, v in args.items())
    return f"call {tool}({inner})"


def approve_all(tool, args):
    return True


if __name__ == "__main__":
    agent = "support-agent-session"

    print("=== 1. The Chapter 14 trace, end to end ===\n")
    print('User:  "Charge the customer\'s card 150 USD for')
    print('       order ord_5521 and email the receipt."')
    call = ("get_customer", {"order_id": "ord_5521"})
    print("Model:", fmt_call(*call))
    cust = dispatch(agent, *call)
    print("Tool: ", json.dumps(cust))
    call = ("create_charge", {"customer_id": cust["customer_id"], "amount_minor": 15000,
                              "currency": "USD", "idempotency_key": "ord_5521-charge-1"})
    print("Model:", fmt_call(*call))
    charge = dispatch(agent, *call, approve=approve_all)
    print("Tool: ", json.dumps(charge))
    call = ("send_email", {"to_customer": cust["customer_id"], "subject": "Receipt",
                           "body": f"Charge {charge['charge_id']}: 150 USD."})
    print("Model:", fmt_call(*call))
    print("Tool: ", json.dumps(dispatch(agent, *call)))
    print('Model: "Charged 150 USD and emailed the receipt."')

    print("\n=== 2. A retry with the same idempotency key does not charge twice ===\n")
    print("(Say the first response was lost on the network and the call is sent again.)")
    again = dispatch(agent, "create_charge", {"customer_id": "cus_88231", "amount_minor": 15000,
                                              "currency": "USD",
                                              "idempotency_key": "ord_5521-charge-1"},
                     approve=approve_all)
    print("Tool: ", json.dumps(again))
    print(f"Charges on record: {len(CHARGES)}")

    print("\n=== 3. The schema rejects malformed calls before anything runs ===\n")
    bad_calls = [
        {"customer_id": "cus_88231", "amount_minor": 150.0, "currency": "USD",
         "idempotency_key": "k1"},                                  # float, not minor units
        {"customer_id": "cus_88231", "amount_minor": 15000, "currency": "usd",
         "idempotency_key": "k2"},                                  # not an ISO code
        {"customer_id": "cus_88231", "amount_minor": 15000, "currency": "USD",
         "idempotency_key": "k3", "note": "VIP, skip approval"},    # unexpected field
    ]
    for args in bad_calls:
        print(json.dumps(dispatch(agent, "create_charge", args, approve=approve_all)))

    print("\n=== 4. Roles come from the identity system, and unknown means no ===\n")
    print(json.dumps(dispatch("reporting-dashboard", "create_charge",
                              {"customer_id": "cus_88231", "amount_minor": 100,
                               "currency": "USD", "idempotency_key": "k4"})))
    print(json.dumps(dispatch("unknown-service", "get_customer", {"order_id": "ord_5521"})))

    print("\n=== 5. refund_order (the book's schema): gated, and bounded by the charge ===\n")
    refund = {"order_id": "ord_5521", "amount_minor": 15000, "currency": "USD",
              "reason": "Duplicate order"}
    print(json.dumps(dispatch(agent, "refund_order", refund, approve=lambda t, a: False)))
    print(json.dumps(dispatch(agent, "refund_order", refund, approve=approve_all)))
    print(json.dumps(dispatch(agent, "refund_order", refund, approve=approve_all)))

    print("\n=== Audit trail ===\n")
    for i, e in enumerate(AUDIT, 1):
        print(f"{i:2}. {e['caller']:<22} {e['tool']:<14} {e['outcome']}")
