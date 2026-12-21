# 0DayNews PoC proxy

Worker Cloudflare che serve solo URL randomizzati `p/<32-hex>.<zip|md>`, applica un rate limit per IP e nasconde il bucket R2 pubblico.

## Deploy

```bash
cd cloudflare-worker
npx wrangler login
npx wrangler deploy
```

URL attuale: `https://0daynews-pocs.sverz1-0daynews.workers.dev`.
Il workflow usa questo URL come `R2_PUBLIC_BASE_URL`; `R2.dev` pubblico va lasciato disattivato.

Rate limit di default: 30 richieste al minuto per IP nel singolo colo. Per un limite globale aggiungi un namespace KV e decommenta `RATE_LIMIT_KV` in `wrangler.toml`.
