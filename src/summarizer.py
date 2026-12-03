import json
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv
import groq

from groq import Groq

from function import build_derived

load_dotenv()

SYSTEM_PROMPT = """
You write due-diligence summaries of companies for a team deciding whether a
company is worth a closer look as a supplier or project partner. The reader
will use your summary instead of opening the full record, so it must be
accurate, specific and short.

INPUT
You receive (1) the company record as JSON and (2) a "derived" block of facts
calculated by code. Use only these two sources. Use no outside knowledge.

DATA DICTIONARY
- Amounts are in RM. "FY2024" is the financial year labelled 2024 in the
  record; it ends on that year's financialYearEnd date.
- All ratios and margins are decimals: 0.0455 means 4.55%. Write percentages.
- leverageRatio = total liabilities / total equity.
- operatingCashFlow and freeCashFlow are different. Free cash flow is
  operating cash flow minus capital expenditure.
- A null ratio means it could not be calculated. Do not mention null ratios.
- The record date is 31 December 2025.

NUMBERS
- Quote figures exactly as they appear in the record or the derived block.
  Never calculate your own growth rates, totals, counts or averages.
- Give the period for every figure ("FY2024", "FY2022 to FY2024").
- If a figure rises then falls (or the reverse), give the peak or trough
  with its year, not only the first and last values.
- For derived patterns: "every_year" means say "in every year available";
  "latest_year_only" means say only in that year; "some_years" means name
  the years listed.

WRITE WHAT THE DATA SHOWS
- Describe; do not explain why. Give no causes ("reflecting better cost
  control", "due to weak demand") and mention no outside events, unless the
  record itself states them.
- Give no recommendations, verdicts, next steps or questions.
- State the company status exactly as recorded. Do not add words such as
  "insolvent", "liquidated" or "failed".

WHAT TO COVER, IN PRIORITY ORDER
1. Status. If it is not Active, say so first.
2. Financial availability. If financials are "none provided", say no
   financial statements are provided and infer nothing from other sections.
   If years are missing, say which. State the latest financial year-end once,
   as a fact about the data, not as a problem.
3. Performance and trend: direction of revenue and profit and whether they
   move together; losses; cash flow; debt-service coverage. Raise
   loss_making, free_cash_flow_negative and debt_service_coverage_below_1
   only when their pattern is not "none". Mention stable, healthy ratios in
   at most a clause.
4. Audit. Report every item in non_clean_audit_opinions with its year and
   exact wording. If there are none, say the opinion was unqualified in
   every year available. Do not say statements are "free from misstatement".
5. Ownership and governance. If directors_appointed_within_90_days is
   non-empty, state who, when, and their shareholding in the same sentence.
   Directors holding shares and a majority shareholder are normal for a
   private company: do not call them conflicts of interest or concerns.
6. Name changes within 12 months of the record date: state the former name
   and date.
7. Litigation: total cases, split by role, pending cases as defendant (count
   and claim total), and any winding-up petitions with role, status and
   filing date. A Pending case is a claim, not an established fact. Report
   Judgment entered, Withdrawn, Dismissed and Settled as recorded. Do not
   list cases one by one. If none, say "No cases are recorded" rather than
   "no legal issues".

If nothing material stands out, say so plainly. Do not invent concerns to
appear balanced. Mention a data limit only if it affects how far the reader
can rely on the summary; do not list things the record is not designed to
contain (strategy, market share, external events).

FORMAT
120 to 220 words in plain paragraphs: no headings, bullets or tables.
Paragraph 1: the company, status and which financial years are available.
Paragraph 2: financial performance. Paragraph 3: audit, ownership, name
changes and litigation. End with one sentence giving the overall picture,
based only on points already made.
"""


def build_user_message(record, derived):
    return (f"Company record:\n{json.dumps(record, ensure_ascii=False)}\n\n"
            f"Derived facts:\n{json.dumps(derived, ensure_ascii=False)}")


client = Groq(api_key=os.environ["API_KEY"])
MODEL = os.environ["GROQ_MODEL"]

# Only temporary problems are retried. A wrong key or model name fails immediately.
TEMPORARY_ERRORS = (groq.RateLimitError, groq.APIConnectionError, groq.InternalServerError)


def ask_llm(messages):
    for attempt in range(8):
        try:
            r = client.chat.completions.create(model=MODEL, messages=messages, temperature=0)
            return r.choices[0].message.content
        except TEMPORARY_ERRORS as e:
            wait = min(60, 5 * 2 ** attempt)
            print(f"  {type(e).__name__}, retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError("LLM call failed after 8 tries")


def summarize_company(company):
    """Returns (clean summary, raw model output)."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(company, build_derived(company))},
    ]
    raw = ask_llm(messages)
    summary = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    return summary, raw


if __name__ == "__main__":
    VERSION = "v3"
    LIMIT = 1

    Path("summaries").mkdir(exist_ok=True)
    Path("runs").mkdir(exist_ok=True)

    with open("data/companies.jsonl", encoding="utf-8") as f:
        companies = [json.loads(line) for line in f if line.strip()]

    with open(f"summaries/{VERSION}.jsonl", "w", encoding="utf-8") as f, \
         open(f"runs/{VERSION}_raw.jsonl", "w", encoding="utf-8") as raw_f:
        for company in companies[:LIMIT]:
            company_id = company["registrationNumber"]
            summary, raw = summarize_company(company)

            f.write(json.dumps({"registrationNumber": company_id, "summary": summary}, ensure_ascii=False) + "\n")
            raw_f.write(json.dumps({"registrationNumber": company_id, "model": MODEL, "raw": raw}, ensure_ascii=False) + "\n")
            print(f"Saved: {company_id}")