"""
Generate synthetic invoice / expense / message data for demo + testing.

Usage:
    python scripts/generate_synthetic_data.py --out data/ --scenarios 3

Produces one scenario per run:
    scenario_N_invoices.csv
    scenario_N_expenses.csv
    scenario_N_messages.json

Scenarios are hand-tuned to exercise different recommendation types:
    - Scenario 1: Healthy cash flow, minor chasing
    - Scenario 2: Moderate stress, one big overdue + delay message
    - Scenario 3: Cash crunch imminent, multiple overdue + expenses due
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path


# Malaysia-flavoured fictional clients (all made-up, no real businesses).
MY_CLIENTS = [
    "Alpha Studio", "Bumbung Cafe", "Sungai Digital", "Kopi Kaw",
    "Rasa Publishing", "Tropika Events", "Bintang Auto", "Merbau Dev",
    "Kilat Marketing", "Lautan Media",
]

MY_EXPENSES = [
    ("Adobe CC subscription", 280),
    ("Office rent (shared space)", 650),
    ("Astro / streaming", 160),
    ("Mobile data plan", 98),
    ("Accounting software", 125),
    ("Domain + hosting renewal", 240),
    ("Printer toner", 185),
    ("Courier (Lalamove credits)", 300),
]

DELAY_MESSAGE_TEMPLATES = [
    "Bro sorry, cashflow tight this month. Can extend another 2 weeks?",
    "Hi, sorry for delay — will settle by end of month, please bear with us.",
    "Can we split into 2 payments ah? Half now, half next month.",
    "Our client hasn't paid us yet, so we need another week. Understand please.",
]

NEUTRAL_MESSAGE_TEMPLATES = [
    "Received the invoice, will process this week.",
    "Thanks, added to our payment run Friday.",
    "Confirmed — paying tomorrow.",
]


def iso(d: date) -> str:
    return d.isoformat()


def make_invoices(n: int, today: date, stress: str) -> list[dict]:
    """
    Build a set of invoices with a controllable stress level:
      - "healthy": mostly paid or on-time
      - "moderate": some overdue
      - "crunch": many overdue + big amounts
    """
    invoices = []
    random.shuffle(MY_CLIENTS)
    for i in range(n):
        client = MY_CLIENTS[i % len(MY_CLIENTS)]
        amount = round(random.uniform(450, 3500), 2)

        if stress == "healthy":
            issued = today - timedelta(days=random.randint(5, 20))
            due = issued + timedelta(days=14)
            status = (
                "paid"
                if due < today - timedelta(days=2)
                else f"due_in_{(due - today).days}d"
            )
        elif stress == "moderate":
            issued = today - timedelta(days=random.randint(10, 40))
            due = issued + timedelta(days=14)
            overdue = (today - due).days
            status = f"overdue_{overdue}d" if overdue > 0 else f"due_in_{-overdue}d"
        else:  # crunch
            issued = today - timedelta(days=random.randint(25, 60))
            due = issued + timedelta(days=14)
            overdue = (today - due).days
            status = f"overdue_{max(overdue, 5)}d"
            amount = round(random.uniform(1500, 5000), 2)  # bigger stakes

        invoices.append({
            "id": f"INV-{i + 1:03d}",
            "client": client,
            "amount_rm": amount,
            "issued": iso(issued),
            "due": iso(due),
            "status": status,
        })
    return invoices


def make_expenses(n: int, today: date) -> list[dict]:
    """Upcoming expenses due within next 30 days."""
    random.shuffle(MY_EXPENSES)
    out = []
    for i in range(n):
        item, base_amount = MY_EXPENSES[i % len(MY_EXPENSES)]
        due = today + timedelta(days=random.randint(1, 30))
        out.append({
            "id": f"EXP-{i + 1:02d}",
            "item": item,
            "amount_rm": base_amount,
            "due": iso(due),
        })
    return out


def make_messages(invoices: list[dict], today: date, stress: str) -> list[dict]:
    """
    Produce client messages. For stressed invoices, some clients signal
    delay in tone — this is exactly the unstructured signal GLM picks up.
    """
    msgs = []
    # Pick invoices that are overdue and inject a delay message for ~half.
    overdue = [i for i in invoices if i["status"].startswith("overdue")]
    for inv in overdue:
        if stress == "crunch" or random.random() < 0.6:
            msgs.append({
                "client": inv["client"],
                "date": iso(today - timedelta(days=random.randint(1, 7))),
                "text": random.choice(DELAY_MESSAGE_TEMPLATES),
            })

    # Add a couple of neutral messages to test signal separation.
    for _ in range(2):
        inv = random.choice(invoices)
        msgs.append({
            "client": inv["client"],
            "date": iso(today - timedelta(days=random.randint(1, 10))),
            "text": random.choice(NEUTRAL_MESSAGE_TEMPLATES),
        })
    return msgs


def write_scenario(out_dir: Path, n: int, today: date, stress: str) -> None:
    invoices = make_invoices(n=6 + (2 if stress == "crunch" else 0), today=today, stress=stress)
    expenses = make_expenses(n=4, today=today)
    messages = make_messages(invoices, today, stress)

    out_dir.mkdir(parents=True, exist_ok=True)

    inv_path = out_dir / f"scenario_{n}_invoices.csv"
    with inv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "client", "amount_rm", "issued", "due", "status"])
        w.writeheader()
        w.writerows(invoices)

    exp_path = out_dir / f"scenario_{n}_expenses.csv"
    with exp_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "item", "amount_rm", "due"])
        w.writeheader()
        w.writerows(expenses)

    msg_path = out_dir / f"scenario_{n}_messages.json"
    msg_path.write_text(json.dumps(messages, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"  [{stress}] scenario {n}: {len(invoices)} invoices, {len(expenses)} expenses, {len(messages)} messages")


def main() -> None:
    p = argparse.ArgumentParser(description="Generate synthetic cash-flow data")
    p.add_argument("--out", default="data/", type=Path, help="Output directory")
    p.add_argument("--seed", default=42, type=int)
    args = p.parse_args()

    random.seed(args.seed)
    today = date(2026, 4, 17)  # fixed for reproducible demos

    print(f"Writing to {args.out.resolve()}")
    write_scenario(args.out, n=1, today=today, stress="healthy")
    write_scenario(args.out, n=2, today=today, stress="moderate")
    write_scenario(args.out, n=3, today=today, stress="crunch")
    print("Done.")


if __name__ == "__main__":
    main()
