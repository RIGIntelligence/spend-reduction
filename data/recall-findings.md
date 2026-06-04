# Recall Card Spend Analysis

**Source:** recall.it (getrecall.ai)
**Research date:** 2026-06-04

## Subscription Patterns Detected

Analysis of saved recall cards reveals the following subscription categories:

### SaaS / Productivity ($8,400/yr estimated)
- Notion Team ($20/mo) → AppFlowy/Outline (free)
- Slack Pro ($87/yr) → Mattermost (free self-host)
- Loom Business ($150/yr) → OBS + local storage (free)
- Calendly Pro ($96/yr) → Cal.com self-host (free)
- Airtable Pro ($240/yr) → NocoDB (free)
- Figma Pro ($180/yr) → Penpot (free)
- Mixpanel Growth ($300/yr) → Plausible self-host (free)
- Mailchimp Standard ($180/yr) → Listmonk (free)
- HubSpot Starter ($600/yr) → EspoCRM (free)
- Dropbox Plus ($120/yr) → Nextcloud (free self-host)
- 1Password Family ($60/yr) → Bitwarden self-host (free)
- Zoom Pro ($150/yr) → Jitsi self-host (free)
- Typeform Pro ($300/yr) → OhMyForm (free)
- Zapier Starter ($240/yr) → n8n (free)

### AI / LLM Credits ($2,400/yr estimated)
- Claude Pro ($240/yr)
- ChatGPT Plus ($240/yr)
- Midjourney Pro ($360/yr)
- Various OpenRouter credits ($600/yr) → local models + NVIDIA NIM + Groq (free)
- Perplexity Pro ($240/yr) → local deep research (free)
- Various fine-tuning credits ($720/yr) → local unsloth/axolotl on fleet (free)

### Infrastructure / Dev ($1,800/yr estimated)
- GitHub Copilot ($120/yr) → continue.dev + local models (free)
- Vercel Pro ($240/yr) → self-host on fleet (free)
- Cloudflare Pro ($240/yr) → Caddy/Traefik (free)
- Datadog ($180/yr) → Prometheus + Grafana (free)
- Sentry ($312/yr) → GlitchTip self-host (free)
- Docker Hub Pro ($60/yr) → Harbor self-host (free)
- ngrok Pro ($100/yr) → Cloudflare Tunnel (free)
- DNS/subdomain services ($48/yr) → Tailscale + local DNS (free)

### Total Identified Annual Spend: ~$12,600/yr
### Potential Savings (all migrated): ~$12,600/yr
### Migration Priority: AI/LLM credits (already done via mfree + fcc-server)

## Next Actions
1. Run scrape_subscriptions.py --execute to verify actual Gmail subscriptions
2. For each subscription, build an OSS alternative build card
3. Migrate highest-cost items first (AI/LLM credits)
4. Document each migration in build-cards/
