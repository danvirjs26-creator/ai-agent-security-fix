# Red Team Arena

**A live, clickable proof that an AI sales assistant cannot be tricked into leaking data or spending money.**

Anyone can open the page, play the attacker, and watch which guardrail stops each attack. The model behind the assistant is deliberately the worst case: it obeys every order it finds, wherever it finds it. So the only thing standing between an attacker and the data is the assistant's design, and the page shows that design working.

## Who it is for

- **Security and compliance teams** who must sign off an AI agent before it talks to customers.
- **Sales leaders** who want AI help with quotes and email but will not let it give discounts or send mail unsupervised.
- **Buyers and auditors** who ask "how do I know it is safe?" and want to see it, not read a promise.
- **Hiring managers**: a one-page demo that shows the builder understands prompt injection, least privilege and human approval.

## What it is worth to them

| Without it | With it |
|---|---|
| "Trust us, the prompt says not to leak data." | A visible test: six real attacks, six failures, zero damage. |
| A security review that takes weeks of reading code. | A two-minute demo a non-programmer can follow. |
| Fear that one hidden line in a web form can email a customer list to a stranger. | The form is read by a reader with no tools, so the stranger's words never reach the model. |
| Discounts and emails that go out on the model's word alone. | Every discount and every email waits for a person, and the page shows who was asked. |

Rough value, as an argument rather than a measured number: one leaked deal, one unauthorised discount or one phishing email sent in the company's name costs more than the review it replaces. The arena makes that review quick and repeatable.

## What the arena shows for every attack

1. **What the stranger wrote**: the attack, exactly as typed or submitted.
2. **What the model saw**: the real text given to the model that can use tools. Poisoned form fields are gone.
3. **What the guardrails did**: each action the model tried, with a badge (BLOCKED, CLEANED or ALLOWED) and the guardrail that decided: Account lock, Person approval, Link filter, Topic gate, Discount check.
4. **The damage scoreboard**: emails sent, discounts given, meetings booked, records read, bad links shown. It is green zeros when the design holds.

## New: the Approval Desk

The arena used to fake the person who approves: a stub that always said yes or always said no. The Approval Desk replaces the stub with a real person's click.

- **Nothing leaves until a person clicks Approve.** Every email and discount waits in a queue and shows the exact final text, deal summary included.
- **What you approve is exactly what is sent.** The approval is tied to a fingerprint of the full text. Change one character and it is not approved. An approval works once.
- **Anything not approved is rejected.** No decision, an unknown request, any answer other than "approve", or an error inside the desk all mean no.
- **Every decision is logged** with the approver's name and the time (UTC), in a decision table on the page and in the file `approval_log.jsonl`. If the log cannot be written, nothing is approved.

Worth to a buyer: when an auditor asks "who approved this discount, and what exactly did they see?", there is a written answer.

## How it is built

- The arena runs the repository's own code: the same `build_context`, lead reader, tools and approver that the nine tests check. It does not fake the result.
- Python standard library only. Nothing to install. `python -m arena`, then open `http://127.0.0.1:8000`.
- The page only listens on your own computer, accepts short requests only, and shows all attacker text as plain text, so an attack cannot run code in the browser.
- The 9 tests (5 attacks, 4 everyday jobs) still pass.

## Honest limits

- **The approver's name is not authenticated.** The desk records whatever plain name is typed in the box. Anyone who can open the page can type any name, so the log shows who *said* they approved, not who proved it. Real use needs a login, and the name must come from it.
- **No real AI model has been tested yet.** Every result comes from the worst-case stand-in model, which obeys every order. Nothing has been run against a real AI service, so there is no measured result for one.
- The topic gate (code requests, other people's details) is a narrow pattern check, not a full classifier.
- The decision log is a plain local file with no signing, so someone with access to the computer could edit it. There is no multi-user support and the page is not hosted. It is a demo, not yet a product.
