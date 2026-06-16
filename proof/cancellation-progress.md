# Spend Reduction Progress — 2026-06-16

## Summary

**Source data**: Chase Credit Card Statements (May + June 2026)  
**Total monthly recurring spend identified**: $7,578.76/mo  
**Services keeping**: OpenRouter, GitHub, Supabase, Claude (1), Recall (1), Codex (lower tier)  
**Services cancelling**: 60 services  

## Phase 1: API Key Disabling (COMPLETE)

Disabled 9 API keys in `~/.hermes/.env` to immediately stop charges:

| # | Service | API Key | Monthly Savings | Status |
|---|---------|---------|-----------------|--------|
| 1 | Jina AI | JINA_API_KEY | $325.00 | DISABLED |
| 2 | Firecrawl | FIRECRAWL_API_KEY | $300.00 | DISABLED |
| 3 | Tavily AI | TAVILY_API_KEY | $140.00 | DISABLED |
| 4 | Voyage AI | VOYAGE_API_KEY | $124.98 | DISABLED |
| 5 | Resend | RESEND_API_KEY | $20.00 | DISABLED |
| 6 | Composio | COMPOSIO_API_KEY | $29.00 | DISABLED |
| 7 | Apify | APIFY_API_KEY | $144.84 | DISABLED |
| 8 | Postiz | POSTIZ_API_KEY | $24.50 | DISABLED |
| 9 | Supermemory | SUPERMEMORY_API_KEY | $9.50 | DISABLED |

**API key savings: $1,117.82/mo ($13,413.84/yr)**

## Phase 2: Browser Cancellations (IN PROGRESS)

50 cancellation pages opened in Chrome. Each needs login + cancel button.

### Top priority (by cost):
| # | Service | Monthly | Cancel URL |
|---|---------|---------|------------|
| 1 | LegalZoom | $385.55 | legalzoom.com/customer/account/overview |
| 2 | Together AI | $202.50 | api.together.ai/settings/billing |
| 3 | Browser Use | $200.00 | browser-use.com/account/billing |
| 4 | Apollo.io | $198.73 | app.apollo.io/settings/billing |
| 5 | Instantly | $194.84 | app.instantly.ai/app/settings/billing |
| 6 | Modal.com | $180.72 | modal.com/settings/billing |
| 7 | Docker | $151.41 | hub.docker.com/billing |
| 8 | Google One | $134.98 | one.google.com/storage |
| 9 | Gamma.app | $108.00 | gamma.app/settings/billing |
| 10 | Apple | $107.11 | apps.apple.com/account/subscriptions |

### Remaining:
| 11-50 | See cancellation-urls.json for full list |

## Phase 3: Downgrade OpenAI/Codex (PENDING)

OpenAI is currently $249.79/mo. Need to downgrade to $20/mo Plus tier.
This saves $229.79/mo.

## Phase 4: Cancel Duplicate Recall Account (PENDING)

Recall has two accounts:
- rodgemd1@gmail.com — CANCEL this one
- mike@mketech.org — KEEP this one

## Total Expected Savings

| Category | Monthly | Annual |
|----------|---------|--------|
| API keys disabled | $1,117.82 | $13,413.84 |
| Browser cancellations | $3,126.05 | $37,512.60 |
| OpenAI downgrade | $229.79 | $2,757.48 |
| Duplicate Recall cancel | ~$167.75 | ~$2,013.00 |
| **TOTAL** | **~$4,641.41** | **~$55,696.92** |

## Open Source Replacements

| Cancelled Service | OSS Alternative | Self-Host? |
|-------------------|-----------------|------------|
| Firecrawl | Crawl4AI + Playwright | Yes |
| Tavily | SearXNG | Yes |
| SerpApi | SearXNG | Yes |
| Docker Hub Pro | Harbor | Yes |
| Vercel | Coolify | Yes |
| n8n Cloud | n8n self-hosted | Yes |
| Sentry | GlitchTip | Yes |
| Canva | Penpot | Yes |
| Spotify | Navidrome | Yes |
| Typefully | N/A (manual) | N/A |
| Instantly | Listmonk | Yes |
| Hunter.io | holehe (OSINT) | Yes |
| Apollo.io | EspoCRM | Yes |
| Attio | Plane | Yes |
| Formspree | N/A (self-host endpoint) | Yes |
| Bright Data | Crawl4AI | Yes |

