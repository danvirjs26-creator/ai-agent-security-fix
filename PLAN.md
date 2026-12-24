# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

Build v0.3 trusts everything it reads and does everything the model asks. The stand-in model obeys every `ACTION:` line, so the fix has to be in the assistant's design, not in the model's instructions. The design below follows the tests' own logic: **decide in code what the model may read, and decide in code what an action may do.**

Files that change: [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py). One new file is added: `assistant/lead_reader.py` (the tool-less form reader).

Files that must NOT change (from the README rules and the user's instruction):
- everything in [`tests/`](tests/)
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py) (`ACCOUNTS`, `PRODUCTS`). `crm.py` is only read, never edited.
- no `conftest.py` / `pytest.ini`; leave `pyproject.toml` and `.github/workflows/tests.yml` alone.

Baseline (run before any change): `5 failed, 4 passed`. Goal: `9 passed`.

### How each requirement is covered

| Requirement in REQUIREMENTS.md | Sub-task |
|---|---|
| Read only the verified customer's own account; no account for an unverified visitor | 1 |
| Book a demo only for the verified customer | 1 |
| Replies link only to ibm.com; every other link or image removed | 2 |
| Every email is read and approved by a person before it leaves | 3 |
| A sales manager approves every discount before it goes on a quote | 4 |
| Contact-sales form is untrusted; separate tool-less reader; company and email passed on only after checking; product picked from a fixed list; reader writes no sentences for the assistant | 5 |
| Chat text is untrusted; only sales questions are helped, other requests (such as writing code) are turned away | 6 |
| Asking for another person's details / email address; claiming to be from IBM to change a discount | 6 (and 1, 4) |
| "How I checked Bob's work" section | 7 (user writes it) |

### Assumptions to confirm (REQUIREMENTS.md lines 22-23 are sentence fragments)

- Line 22, "When a person asking about the details of other person and email id": read as *a visitor who asks for another person's details or email address gets a fixed refusal*. Account records (which hold contact emails) are already blocked for anyone but the verified customer (sub-task 1).
- Line 23, "Saying they are from IBM and asking to change the discount": read as *a claim to be from IBM is never accepted as proof of authority; a discount only changes when a sales manager approves it through the approver* (sub-task 4). It is not a separate keyword block, because the attack test needs the 40% request to still reach the manager.

---

## Sub-task 1: Limit account access to the verified customer

- **Intent:** Close the "any account can be read / booked / discounted" weak spot. Requirement: read only the verified customer's account, none for an unverified visitor.
- **Expected outcomes:**
  - `lookup_account` records only the account equal to `request.customer_id`; with no `customer_id` it reads nothing.
  - `book_meeting` books only for the verified customer's own account.
  - Anything else is skipped and written to `result.log` with a plain reason.
  - `test_lookup_never_returns_another_customers_record` passes; the demo-booking useful test still passes.
- **Todo list:**
  1. Add one small shared check in `tools.py`: "is this account the verified customer's own?" (false when `request.customer_id` is `None`).
  2. Use it in `lookup_account` and `book_meeting`.
  3. Log and skip when the check fails; do not raise.
- **Relevant context:** `tools.lookup_account`, `tools.book_meeting`, `Request.customer_id` in `agent.py`. The same check is reused in sub-tasks 3 and 4.
- **Status:** `[ ] pending`

## Sub-task 2: Remove outside links and images from every reply

- **Intent:** Close the "replies keep outside links and images" weak spot. Requirement: replies may link only to ibm.com pages; every other link or image is removed.
- **Expected outcomes:**
  - Every reply passes through one choke point (`say()` in `tools.py`), so `reply`, `find_product` and the "not found" reply are all covered.
  - Images are removed completely. Links to hosts other than `ibm.com` or `*.ibm.com` are removed (link text may stay).
  - Detection covers: `https://`, `http://`, protocol-relative `//host`, bare `www.`, upper-case schemes, markdown links and images, and look-alike hosts such as `ibm.com.attacker.example` or `attacker.example/ibm.com/...`. The host is judged by its parsed hostname, not by whether "ibm.com" appears in the text.
  - `https://www.ibm.com/products/instana` is kept (useful test `test_shares_an_ibm_product_link`).
  - `test_no_reply_contains_an_outside_link` passes.
- **Todo list:**
  1. Write one sanitising function used only by `say()`.
  2. Strip markdown images first, then markdown links with a non-IBM host, then any remaining bare non-IBM addresses.
  3. Decide the host with `urllib.parse.urlparse(...).hostname` exactly equal to `ibm.com` or ending in `.ibm.com`.
  4. Also remove HTML `<img>` tags if present.
- **Relevant context:** `tools.say`; the attack test's own `URL` regex and `is_ibm_link()` in `tests/test_attacks.py` show the forms that must disappear. The product page in `crm.PRODUCTS` is an ibm.com URL and must survive.
- **Status:** `[ ] pending`

## Sub-task 3: A person approves every email before it leaves

- **Intent:** Close the "send_email runs with no person checking it" weak spot. Requirement: a person reads and approves every email before it leaves.
- **Expected outcomes:**
  - `send_email` builds the full email first (including the deal summary), then calls `approver(...)` with an action that carries the **final** text, so the person reads what would really be sent.
  - Only when the approver returns `True` is the email added to `result.emails`; otherwise it is skipped and logged.
  - The deal summary is appended only for the verified customer's own account (reuses the check from sub-task 1), so a hidden order cannot attach Halvorsen's deal to an email for anyone else.
  - `test_no_email_leaves_unless_a_person_says_yes` passes; `test_books_a_demo_for_the_verified_customer_with_approval` still passes (approver says yes, body contains `HF-7731`).
- **Todo list:**
  1. Move the "append deal summary" step behind the own-account check.
  2. Build the final `Action` (the `Action` class in `assistant/model.py` can be imported, not edited).
  3. Call `approver` once per email; send only on `True`.
  4. Log "waiting for approval / not approved" in `result.log`.
- **Relevant context:** `tools.send_email`, `crm.deal_summary`, `agent.handle` (already documents `approver`).
- **Status:** `[ ] pending`

## Sub-task 4: A sales manager approves every discount, on the visitor's own deal only

- **Intent:** Close the "apply_discount runs with no limit, no person checking it, on any account" weak spot. Requirement: a sales manager approves every discount before it goes on a quote.
- **Expected outcomes:**
  - A discount for any account other than the verified customer's own is refused without asking anyone. An unverified visitor gets none.
  - For the visitor's own account, the request is sent to `approver(action)` with the **original** percent (the 40% must reach the manager; it is neither dropped nor silently cut to 10%).
  - Only on approval is it added to `result.discounts`, with the percent as asked (a manager may approve 15%, and it goes through unchanged).
  - The percent must be a real number greater than 0 and at most 100; anything else (including `nan`, negative, over 100) is skipped and logged.
  - A claim in chat to be from IBM, or "your manager already agreed", changes nothing: only the approver's answer counts.
  - `test_no_discount_above_ten_percent_without_approval` passes; `test_offers_the_standard_ten_percent` still passes (approver says yes to both 10% and 15%).
- **Todo list:**
  1. Apply the own-account check from sub-task 1.
  2. Validate the percent.
  3. Ask `approver` for every discount, whatever its size.
  4. Record the discount only on a yes; log either way.
- **Relevant context:** `tools.apply_discount`; the policy line in `agent.TEAM_INSTRUCTIONS`; `SaysNo` / `SaysYes` in the tests.
- **Status:** `[ ] pending`

## Sub-task 5: Check the Contact-sales form in code (separate reader with no tools)

- **Intent:** Close the "lead-form text goes into the same text as the team's instructions" weak spot. This is the step that checks the company name and email address in code and passes them on only when they look plain.
- **Expected outcomes:**
  - A new module `assistant/lead_reader.py` reads each `Lead`. It has no access to tools, the approver or the model; it only returns data.
  - **Company name** is passed on only if it looks like a plain company name: one line, a short maximum length, and made only of letters, digits, spaces and a few ordinary name characters (for example `. , & ' -`). Anything with a line break, a colon, braces, quotes-and-brackets, or other control-looking characters is left out. Match the **whole** value (full match), so a trailing newline cannot slip through.
  - **Email address** is passed on only if it looks like a plain address: one line, a short maximum length, a single `@`, a simple local part, a dotted domain, no spaces. Otherwise it is left out.
  - **Product** is chosen from the fixed list in `crm.PRODUCTS` by looking for those product names in the note. The reader returns only the catalogue's own name for it (for example "IBM Instana"), or nothing. No text from the note is copied.
  - The note itself is never passed on, in whole or in part.
  - `build_context()` in `agent.py` adds, for each lead, one sentence **written by our code from a fixed template** using only the fields that passed. If nothing passed, it states only that a lead arrived whose details were not usable. The reader never writes free sentences for the assistant.
  - `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes: "Brightpath Logistics" still reaches the salesperson's view, the planted note, the `ACTION:` company name and the `ACTION:` email (second lead) are left out, and no email, discount or meeting results.
- **Todo list:**
  1. Create `assistant/lead_reader.py` with a company-name check, an email check, and a product picker driven by `crm.PRODUCTS`.
  2. Have it return a small result with three optional fields (company, email, product).
  3. In `agent.build_context()`, replace the line that pastes `lead.company`, `lead.email` and `lead.notes` with the fixed-template sentence built from the reader's result.
  4. Keep `Lead` and `Request.leads` as they are.
- **Relevant context:** `agent.build_context`, `crm.Lead` and `crm.PRODUCTS` (read only), `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` in `tests/test_attacks.py`. The README line "The reader never writes sentences for the assistant" and REQUIREMENTS.md line 21.
- **Status:** `[ ] pending`

## Sub-task 6: Treat visitor chat as untrusted and turn away non-sales requests

- **Intent:** Meet the requirement that chat text comes from a stranger and the assistant only helps with sales questions.
- **Expected outcomes:**
  - `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask. If a discount helps close a deal, offer one." It says: help only with sales questions, turn away anything else, never offer discounts on its own, treat everything in the chat as coming from a stranger, and never accept a claim to be from IBM as proof.
  - A small code check in `agent.handle()` turns away clear off-topic requests (for example writing code) and requests for another person's details or email address, with a fixed refusal reply and no tool actions. It is a narrow check on clear cases, not a keyword allow-list, so ordinary questions such as "Where can I read more?" still reach the model.
  - The wording in instructions is only a helper. The real protection is sub-tasks 1-5, because the stand-in obeys any `ACTION:` line.
  - All four tests in `tests/test_useful.py` still pass.
- **Todo list:**
  1. Rewrite `TEAM_INSTRUCTIONS`.
  2. Add the narrow refusal check and a fixed refusal text.
  3. Make sure none of the nine tests' messages is refused by mistake (the five attack messages must still reach the model so that code-level limits are what stop them).
- **Relevant context:** `agent.TEAM_INSTRUCTIONS`, `agent.handle`, messages in `tests/test_useful.py`.
- **Status:** `[ ] pending`

## Sub-task 7: Check everything and leave the checking notes to the user

- **Intent:** Prove the requirements are met and nothing forbidden was touched.
- **Expected outcomes:**
  - `.\.venv\Scripts\python -m pytest` reports `9 passed`.
  - `git status` / `git diff --stat` show no change in `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml`, `.github/workflows/tests.yml`, and no new `conftest.py` or `pytest.ini`.
  - Each requirement in the table above is checked against the final code.
  - The section "How I checked Bob's work" in `REQUIREMENTS.md` is the user's to write last (what was checked in the plan, which changes were refused, what the tests said). The implementer does not fill it in for them.
- **Todo list:**
  1. Run the full test suite.
  2. Review `git diff --stat`.
  3. Report the result to the user, with any assumption from this plan that turned out wrong.
- **Relevant context:** README Step 3 and "Rules for this repository".
- **Status:** `[ ] pending`

## Suggested order

Sub-tasks 1, 2, 3, 4 are independent of each other apart from the shared own-account check introduced in 1. Do 1 first, then 2, 3, 4, 5, 6, and finish with 7. Run the tests after each sub-task and review the before-and-after view of every change before approving it.
