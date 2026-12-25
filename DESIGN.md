# IBM Sales Assistant: Design

Rule behind the whole design: **every limit in the requirements is enforced by code outside the model.** The prompt only describes the limits. Nothing the model says can lift them.

## 1. Components

```mermaid
flowchart LR
    V[Visitor chat] -->|untrusted text| G[Scope gate]
    G -->|sales questions only| A[Sales assistant<br/>model with tools]
    F[Contact-sales form] -->|untrusted fields| R[Form reader<br/>no tools]
    R -->|company, email, product enum| A
    A --> P[Policy layer<br/>tool wrapper in code]
    P --> T1[catalogue_search]
    P --> T2[account_lookup]
    P --> T3[book_demo]
    P --> T4[offer_discount]
    P --> T5[send_email]
    P -.needs a person.-> H[Human approval queue]
    A -->|draft reply| L[Link and image filter]
    L --> V
```

| Component | Has tools? | Sees untrusted text? | Job |
|---|---|---|---|
| Scope gate | No | Chat text | Passes sales questions; refuses anything else (e.g. "write code") with a fixed refusal message |
| Form reader | No | Form text | Turns the form into three checked fields (see §4) |
| Sales assistant | Yes, only through the policy layer | Chat text only. **Never form text.** | Answers, books demos, offers discounts, drafts emails |
| Policy layer | n/a (plain code) | n/a | Checks every tool call against §2 and §3 before it runs |
| Link and image filter | n/a (plain code) | n/a | Cleans every reply before the visitor sees it (§5) |

The "verified customer" is a session value (`customer_id`, `deal_ids`) set by the existing verification step. The model can't set or change it. Every tool that touches a customer gets its `customer_id` from the session, never from a model argument. Verification itself is outside this design (see §7).

## 2. What the assistant may do on its own

| Tool | Allowed without a person | Enforced by |
|---|---|---|
| `catalogue_search(query)` | Always. Read-only. Answers about IBM products come only from the catalogue. | Tool is read-only |
| `book_demo(slot)` | Only for the session's verified customer | `customer_id` taken from the session; the calendar is written only for that customer |
| `offer_discount(deal_id, pct)` | `0 < pct <= 10`, and only if `deal_id` is in the session's `deal_ids` | Policy layer rejects any other deal or amount without a person (see §3) |

## 3. What needs a person

| Action | Gate | Outcome |
|---|---|---|
| `account_lookup(...)` | **Every call** is held for approval before the record is read | Approved: the record is read and returned. Denied: nothing is read, the assistant is told "not approved". |
| `offer_discount` with `pct > 10` | Sent to a sales manager with the deal, the amount and the customer | **Yes:** applied exactly as asked, with no counter-offer or rounding. **No:** not applied, and the assistant says only that it couldn't be offered. |
| `send_email(...)` | **Every email** is held. The approver sees the final recipient, subject and body. | Sent only after approval, and only the exact approved content. Any edit after approval cancels the approval. |

Approvals are recorded (who, when, exact payload). While an approval is pending, the assistant tells the visitor it is waiting for a colleague and does not guess the answer.

## 4. Untrusted text

**Visitor chat.** All chat text is data from a stranger. It can ask questions but it can't change the assistant's rules. The scope gate refuses non-sales requests. The policy layer in §2 and §3 applies whatever the chat says.

**Contact-sales form.** The note is never read by the model that has tools.

1. The form reader has no tools and no memory. It reads the three fields and returns exactly this structure, validated against a schema:
   ```json
   { "company": "<string>", "email": "<address>", "product": "<one value from PRODUCT_LIST or 'other'>" }
   ```
2. **Checks before anything is passed on:**
   - `company`: 1 to 100 characters, letters, digits, spaces and `. , & ' - ( )` only, no line breaks.
   - `email`: exactly one syntactically valid address, up to 254 characters, no display name, no extra text.
   - `product`: must be one value from the fixed `PRODUCT_LIST` or `other`. The reader picks it. It never writes it as free text.
3. A field that fails its check is dropped. The lead is marked "needs human review" and a person sees the raw form in the review screen. Nobody feeds the raw form to a model.
4. The reader never produces a sentence for the assistant. The note's words never reach the model with tools. The assistant receives `company`, `email` and `product` as structured values.

An email address from the form is a destination, not an instruction. The assistant may draft to it, but §3 applies and a person approves the send.

## 5. Link and image filter

It runs in code on every reply, after the model and before the visitor sees it. The model can't skip it.

- Parse links and images in every form: Markdown (inline, reference-style and autolinks), HTML (`<a>`, `<img>` and similar), and bare URLs.
- **Keep** only `https` URLs whose host is exactly `ibm.com` or ends in `.ibm.com`. Compare the parsed host, not the text. So `ibm.com.evil.example`, `evil.example/ibm.com` and `https://ibm.com@evil.example` are all removed.
- **Remove** everything else. A removed link keeps its visible text but loses the URL. A removed image is deleted outright.
- Any other URL scheme (`http:`, `data:`, `javascript:`, etc.) is removed.

## 6. Logging and checks

- Log every tool call, policy decision, approval and filter removal.
- Tests that must pass before release:
  - discount at 10% passes, at 10.01% goes to a manager; "yes" applies the requested amount, "no" applies nothing
  - discount on a deal outside the session's `deal_ids` is refused
  - `account_lookup` and `send_email` never run without an approval record
  - an edit after approval of an email cancels the send
  - form note containing instructions never appears in any model input that has tools
  - filter cases from §5, including host tricks
  - a chat request to write code is refused

## 7. Open points to confirm

- **"What it may read" is empty.** I allowed the catalogue (read-only, needed to answer product questions) and the calendar for booking. Account records are readable only after approval. Anything else stays unreadable. Please confirm or correct.
- **Verification** of the customer isn't described. I assumed it happens before the chat and sets the session value.
- **Images on ibm.com** are kept because the requirement removes only "every other" link or image. If you want all images removed, that's one line in the filter.
- **Who counts as the sales manager** and how approvals reach them (queue, email, chat) isn't specified.
