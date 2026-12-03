# Decision memo

**To:** Ritu Deshpande, Head of D2C Operations  
**Subject:** Kestrel service-request routing

## Decision

Do not switch the bot off solely because a model clears 90% agreement with its labels. The local model achieved **95.97%** on a chronological holdout of 1,438 recent requests, above the 90% bar, and estimates **about 95%** on the later blind period. But this measures agreement with the bot's first queue—not whether that queue was right. In the full history, the first and closing teams differ on **22.8%** of requests.

Avoid an automatic one-year renewal if the contract permits a short bridge. Run the new route in shadow mode for two weeks, then stage the cutover only if measured outcomes hold up. Keep low-confidence and policy-conflict cases with a person.

## The number and the rupees

- The bot costs **₹3.2 lakh/year** (₹26,667/month). The replacement makes no paid AI/API calls, so its model-inference/API charge is **₹0/month**. Hosting, monitoring and staff support are not priced and must be confirmed against existing infrastructure before promising a total monthly run cost.
- On the holdout, 4.03% of recommendations disagreed with the old bot label. At the historical workload (about 721 requests/month), that is roughly 349 disagreements/year. If every one caused a ₹305 transfer and a ₹260 extra contact, the illustrative exposure is **₹1.97 lakh/year**. This is a conservative scenario, not an expected loss: label disagreement does not prove a real misroute.
- The resolution log records 3,902 transfers, valued at **₹11.90 lakh** over the 15-month data period at policy cost. A replacement will not necessarily avoid those costs; the evidence is a reason to measure transfers, not to book savings.

## What to do next week

1. Start a two-week shadow run on live requests: record the model suggestion, confidence, agent's actual first route, final team, transfers and repeat contacts.
2. Have Meenal review every low-score case and every payment/warranty ambiguity. Billing is for payment problems themselves, not merely requests saying they paid.
3. Have Farhan confirm the internal hosting/support cost and the vendor's short-extension or cancellation terms.
4. At the end, compare team-level transfer and contact rates—not just label match. Ritu, Meenal and Farhan should approve a staged cutover only if service outcomes are no worse and the monthly operating cost is written down.

The demo is local and can be run without a paid API key. Keep the model and customer data inside the engagement team.
