# 0dayNews · Servizio editoriale

Pacchetto indipendente per un Worker privato con database D1. GitHub Pages serve il lettore statico. Il lettore pubblico non importa questi moduli e il push del codice non distribuisce il servizio né le copie.

## Prova locale

Da `services/editorial`, con Node.js 22.13 o successivo, eseguire `npm ci --ignore-scripts` e `npm test`. Il test usa SQLite in memoria e risposte RSS fittizie. Verifica permessi, richieste simultanee, limite di frequenza, guasti, deduplicazione, revisioni, conservazione dopo la rimozione, date, integrità, Markdown e ZIP. Non effettua chiamate alle testate.

## Configurazione privata

1. Applicare `schema.sql` a un database vuoto e collegarlo al Worker come `DB`. Includere la dipendenza `sax` nel bundle server.
2. Importare `createEditorialService` da `index.js` nell'adattatore del proprio hosting. Passare `{ isOwner }` e inoltrare le richieste private a `service.fetch(request, env)`. La funzione server `isOwner(request, env)` deve verificare l'identità autenticata del proprietario tramite il provider. Senza conferma esplicita il servizio risponde 403 su ogni percorso. Tenere l'intero servizio dietro l'accesso privato. Origine e intestazione del POST da sole non autenticano nessuno.
3. Il servizio parte vuoto. Il parametro facoltativo `history` accetta al primo controllo un array server di sole schede editoriali autorizzate con `id`, `source`, `title`, `added` in secondi Unix ed eventuali `why`, `why_en`, `url`. L'importazione conserva una sintesi breve o i metadati. Tenere testi, configurazione di accesso e database fuori dal repository.

## Percorsi privati

- `POST /api/refresh` sulla stessa origine, senza parametri né corpo, con `X-Edition-Check: 1`. Controlla i 16 feed pubblici configurati. Altre due testate sono previste per lo storico. Le richieste simultanee ricevono 202 durante un lavoro attivo, quelle ravvicinate 429 per cinque secondi.
- `GET /api/check` restituisce lo stato. `checked` e `partial` distinguono controlli completi e parziali. `added` conta gli articoli nuovi e univoci dopo la rilettura dal database. In caso di errore o attesa scaduta non dedurre che non ci siano novità.
- `GET /data.js` espone l'edizione al lettore privato. `GET /wiki/?lang=it` ed `en` permettono di consultare le versioni. Il server conserva la data di acquisizione della singola versione separata dalla pubblicazione e dall'archiviazione. Se manca, la segnala come sconosciuta.
- `GET /raw/<versione>-<impronta>.md` scarica la copia indicata dal suo nome esatto. `GET /wiki/news.zip` esporta versioni, pagine per tema e fonte, indice, schema e registro. I percorsi `/index.md`, `/schema.md` e `/log.md` sono disponibili separatamente.

Le descrizioni dei feed producono estratti brevi e parziali. Il servizio non scarica le pagine degli articoli né gli allegati. Conserva le revisioni precedenti quando un contenuto cambia o esce dal feed. Non richiede chiavi GitHub, modelli esterni o un processo sul computer del lettore.
