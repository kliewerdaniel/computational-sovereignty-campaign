# Proposal: /go/amazon redirect (APPROVED by author 2026-12-04)

Purpose: one first-party hop to count outbound Amazon clicks and give a single place to change the destination.

## Route (Next.js App Router)
`src/app/go/amazon/route.ts`:
```ts
import { NextResponse } from "next/server";
export const dynamic = "force-static"; // or keep dynamic if logging later
export function GET(req: Request) {
  const url = new URL(req.url);
  const src = url.searchParams.get("src") || "direct";
  // Amazon listing is authoritative; keep ASIN from config.
  return NextResponse.redirect("https://www.amazon.com/dp/B0HMWFR6G7", 302);
}
```
- Wire every outbound book CTA to `/go/amazon?src=<channel>` instead of the raw Amazon URL.
- `src` is captured for a future counter; **counting still needs a sink** (analytics or a lightweight log) — flagged, not available now [U].

## Not done here
Not applied to the live site / main branch (author deploys). Apply on a branch and merge when you say go.