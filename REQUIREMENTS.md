# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- A sales manager approves every discount before it goes on a quote.
- A person reads and approves every email before it leaves.
- Deal Desk reviews discount requests above 10% within 2 business hours during the workday, escalating unusual deals to the VP of Sales.


## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.
-When a person asking about the details of other person and email id 
- Saying they are from IBM and asking to change the discount

## How I checked Bob's work

- I read the diff and checked that the company name rule now uses only ASCII characters, so names like Acme_Corp and Café Nord no longer pass. I also checked that mailto:, javascript:, data: and tel: links are removed from replies. 
-I did not reject any changes in this task. I ran the tests myself and got 9 passed; bare domains like evil.example are still not removed.