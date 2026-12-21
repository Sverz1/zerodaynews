# 0DayNews PoC proxy

Worker Cloudflare che serve solo URL randomizzati `p/<32-hex>.<zip|md>`, applica un rate limit per IP e nasconde il bucket R2 pubblico.

## Deploy

```bash
cd cloudflare-worker
npx wrangler login
npx wrangler deploy
```

Poi:
1. Prendi l'URL `https://0daynews-pocs.<subdomain>.workers.dev`.
2. Metti quello come secret `R2_PUBLIC_BASE_URL` su GitHub.
3. Disabilita `R2.dev` public access dal bucket `0daynews-pocs`, così i file sono raggiungibili solo dal Worker.
4. Rigenera `archive_url` con `python3 -B scripts/archive_pocs.py` oppure aggiorna i link esistenti.

Rate limit di default: 30 richieste al minuto per IP nel singolo colo. Per un limite globale aggiungi un namespace KV e decommenta `RATE_LIMIT_KV` in `wrangler.toml`.
