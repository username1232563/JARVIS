# JARVIS phone and payments integrations

These integrations are planned behind explicit permissions. No real calls, charges, refunds or customer messages are enabled by this document.

## Stripe

Implementation target:
- Use Stripe's official API and hosted Checkout; never collect card numbers or CVC values in JARVIS.
- Begin in Stripe test mode with test products and test webhooks.
- Verify webhook signatures before changing local order state.
- Store secret keys in Windows Credential Manager, not source code, environment examples, SQLite or logs.
- Require a human approval screen before creating a live payment link, refunding, or changing a customer's payment.
- Show the amount, currency, customer/order reference and action before confirmation.
- Live merchant onboarding and payout details must be managed by an eligible adult/business owner.

## Sales follow-up calls

Implementation target:
- Use an official telephony provider such as Twilio or another provider with a documented API.
- Require a verified caller ID and an explicitly configured destination number.
- Trigger calls only from a confirmed paid order event, not from a model's guess.
- Require the customer to have agreed to the follow-up call and provide opt-out handling.
- Read a preview script to the account owner before enabling automated calls.
- Log provider call ID, time, status and consent evidence; do not record calls by default.
- Add rate limits, quiet hours, retry limits and a global stop switch.

## Permission boundary

Payment, refunds, outbound calls, SMS and emails are high-impact external actions. JARVIS must create a proposal with the exact recipient, amount or script and wait for explicit approval. The model may draft the action but must never call provider APIs directly or access API secrets.
