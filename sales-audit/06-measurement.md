# Phase 6 — Measurement design

Only completed purchases count. Clicks/impressions/followers are not sales.

## Link tracking
- UTM on every link to danielkliewer.com: `?utm_source=<channel>&utm_medium=<type>&utm_campaign=<camp>`.
- **Proposed own-site redirect** `/go/amazon?src=<channel>` to count outbound Amazon clicks. **Flagged: needs author approval.** It converts an uncountable Amazon hop into a countable first-party click.

## weekly-metrics.csv schema
`week, channel, asset, published, qualified_traffic, purchase_intent, units, notes`

## Weekly manual entry (author)
From the KDP report: `units, date`. [U: only the author can see KDP.]

## One-page weekly report template
1. Published (what, where)
2. What got attention
3. Qualified traffic (UTM)
4. Purchase intent (questions, "how do I buy", email replies)
5. Units (KDP, manual)
6. What failed
7. What changes next week

## Rules
- Never report an outbound click as a sale.
- No analytics source exists locally [V: P0]; all traffic numbers are self-reported via UTM until the author provides analytics.