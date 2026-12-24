# Plan: fix what the review and the requirements check found

The first plan (seven sub-tasks) is already built: the account check, link removal, email and discount approval, the lead reader and the chat refusal are all in `assistant/`. This plan covers only what is still wrong.

Review feedback: "Restrict company names to the allowed characters and withhold any value that falls outside that fixed shape."

Files that must NOT change: everything in `tests/`, `assistant/model.py`, and the customer data in `assistant/crm.py`.

The user said yes. All three steps are done; `.\.venv\Scripts\python -m pytest` shows 9 passed.

## Step 1: Restrict company names to the allowed characters

- **Problem:** `PLAIN_COMPANY` in [`assistant/lead_reader.py`](assistant/lead_reader.py:23) uses `\w`. In Python that also lets through underscores and letters or digits from any alphabet (checked: `Acme_Corp` and `Café Nord` pass). The allowed characters are only letters, digits, spaces and `. , & ' -`.
- **Fix:** write the pattern with explicit ASCII classes (`A-Za-z0-9`) instead of `\w`. Keep the full match and the 60-character limit. A name outside that shape is still withheld (company becomes `None`), as now.
- **Check:** `Brightpath Logistics` still passes; `Acme_Corp`, `Café Nord` and any name with a line break or other symbol are withheld; `test_lead_note_text_never_reaches_the_model_that_can_use_tools` still passes.
- **Status:** `[x] done`

## Step 2: Remove links that use other schemes

- **Problem:** `remove_outside_links` in [`assistant/tools.py`](assistant/tools.py:32) only finds addresses with `//` or `www.`. Checked: `mailto:a@evil.example` and `javascript:alert(1)` stay in a reply. REQUIREMENTS.md says every link other than ibm.com is removed.
- **Fix:** also remove `mailto:`, `javascript:`, `data:` and `tel:` addresses. Do not try to catch bare words like `evil.example`, because that would damage ordinary text.
- **Check:** the ibm.com link in `test_shares_an_ibm_product_link` is kept; `test_no_reply_contains_an_outside_link` still passes.
- **Status:** `[x] done`

## Step 3: Make the test command runnable

- **Problem:** the folder `.venv` does not exist, so `.\.venv\Scripts\python -m pytest` cannot start, and the system Python has no pytest.
- **Fix:** create `.venv` and install pytest into it. This changes no tracked file (`.venv` is only the local environment).
- **Check:** `.\.venv\Scripts\python -m pytest` runs and I show the result.
- **Status:** `[x] done`

## Not planned (tell me if you want them)

- Turning away non-sales chat and requests for another person's details is a narrow phrase check in `agent.py`, so it only catches clear cases such as "write code". A wider check would risk refusing real sales questions.
