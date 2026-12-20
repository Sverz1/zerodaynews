# 0dayNews

[0dayNews](https://sverz1.github.io/zerodaynews/) è un osservatorio indipendente di cybersecurity in italiano e inglese: feed pubblici, CVE, advisory, PoC pubbliche, KEV e aggiornamenti live. Il sito è statico, senza account, backend o dipendenze a runtime.

## Avvio locale

```bash
python3 scripts/serve.py 4173 0.0.0.0
```

- Italiano: http://localhost:4173/
- English: http://localhost:4173/?lang=en
- Proxy AI locale: `POST /api/prompt` (solo loopback; usa `OPENROUTER_API_KEY`, `~/.strix/keys/openrouter` o `~/.pi/agent/auth.json`)

## Funzioni

- **Feed e annunci**: tutti gli elementi validi dei feed vengono conservati, senza tetti globali o per fonte. Advisory, CISA, CERT-AGID, CISA News, KEV e titoli con CVE, patch o hotfix non vengono filtrati come rumore. Gli elementi a basso segnale restano disponibili con «Scartate». Se un feed fallisce o risponde poco, lo snapshot precedente viene preservato.
- **CVE e severità**: codice CVE monospaziato con gravità e punteggio; tacche della timeline colorate con la severity massima del giorno (critica lilla, alta corallo, media menta, bassa azzurra, neutra senza CVE).
- **PoC pubbliche**: ogni notizia con repository pubblici validi mostra un badge `PoC ×N` ben visibile nella riga e una sezione dedicata nel dettaglio con tutti i repository verificati e linkati direttamente. Filtro rapido `PoC` nella sidebar. I repository non raggiungibili vengono scartati dal controllo link e gli URL reali delle PoC vengono passati anche ai prompt operativi.
- **Fonti offensive e ricerca**: alle fonti esistenti si aggiungono Exploit-DB, Full Disclosure, oss-sec, watchTowr Labs, ProjectDiscovery, OffSec, Hack The Box e Metasploit, con gli stessi filtri, monogrammi, raggruppamento e controllo link del resto delle fonti.
- **Link verificati**: controllo HTTP di articoli, riferimenti, fix, advisory e PoC; niente link `#` o 404 pubblicati. Fallback HEAD/GET e retry per evitare falsi negativi.
- **Prompt operativi generati da OpenRouter**: `Correzione/Fix` (fix verificato, re-exploit controllato e controllo log di breach), `Prompt difesa` (triage e hunting), `Prompt red` (exploit attivo controllato in scope autorizzato con PoC pubbliche reali) e `Prompt purple` (scudo e spada: exploit, rilevamento, fix, re-exploit e verifica log) vengono creati dal modello OpenRouter e poi copiati o modificati nel lettore. In locale il server usa la chiave OpenRouter del server tramite `/api/prompt`; su GitHub Pages la chiave OpenRouter si inserisce in Impostazioni e resta nel browser.
- **Timeline laterale**: trascina o clicca in qualsiasi punto della colonna destra per aprire il giorno più vicino, con CVE cliccabili, animazione di salita e preview stabile senza dover colpire la linea.
- **Lettura**: ricerca `/`, filtri per categorie, fonti, genere, periodo, salvataggi, preferiti, scartate, tema chiaro/scuro, lingua IT/EN, note dell'osservatore, «La vicenda», Breaking e Macchina Zero in stile pixel retrò.
- **Aggiornamento**: workflow GitHub Actions e cron esterno aggiornano `data.js`; la pagina controlla gli aggiornamenti ogni minuto.

## Build e test

Python 3.11 o successivo, sola libreria standard per il generatore.

```bash
python3 -B scripts/build_data.py
python3 -B scripts/build_data.py --check-links
python3 -B -m unittest discover -s scripts -p 'test_*.py'
node scripts/test_editorial.cjs
```

Il workflow `.github/workflows/update-data.yml` aggiorna solo 0dayNews e pubblica `data.js` quando cambia.

## Crediti

La firma “cloned from enkk with” rimanda a [Osservatorio AI di Enkk](https://enkk.me/aio/). Progetto indipendente, non affiliato a Enkk. Icona di Macchina Zero da [antirez/macchinazero](https://github.com/antirez/macchinazero), licenza MIT. Inter e IBM Plex Mono sono locali, con [licenza OFL](assets/fonts/OFL.txt). Titoli, favicon e marchi restano dei rispettivi titolari.
