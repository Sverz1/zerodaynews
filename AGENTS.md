# 0dayNews — regole di design

Queste regole valgono per le modifiche alla UI. Prima di cambiare aspetto o comportamento, controllare l’anteprima corrente: è il riferimento visivo, non un invito a modificare il sito pubblico. Non accorpare redesign, modifiche ai dati e cambi di comportamento nello stesso intervento.

## Feed: la notizia viene prima

- Titolo e sintesi breve sono la gerarchia primaria. Data, fonte, CVE e comandi restano leggibili ma secondari.
- Ridurre l’altezza tra il separatore giornaliero e la prima notizia, e tra le notizie dello stesso giorno. Stringere i vuoti prima di rimpicciolire il testo o i bersagli di clic. Evitare contenitori e righe vuote solo per decorazione.
- L’Advisory in evidenza usa la stessa griglia e gli stessi allineamenti delle notizie ordinarie. Si distingue con una sola barretta arancione e la dicitura Advisory al passaggio o da tastiera, non con un banner che aggiunge altezza. Il contenuto del dettaglio resta disponibile. Il resto del feed segue data e ora in ordine decrescente. Distinguere “Advisory first” da “Latest”, che è cronologico senza pin.
- Nelle schede ordinarie tenere la data del giorno sulla fascia dei comandi, una sola volta per gruppo. L’orario della singola notizia è più in basso a sinistra; la freccia discreta è sotto l’orario, all’altezza dell’inizio della sintesi, non accanto al titolo. Su schermi stretti dare priorità alla leggibilità e al bersaglio touch, senza mettere data e orario sulla stessa riga. Preservare focus, nome accessibile e `aria-expanded`. I dettagli danno contesto o informazioni aggiuntive, non duplicano la scheda.

## Azioni, fonti e categorie

- Le azioni della notizia stanno in alto a destra, in una barra coerente. Le etichette al passaggio o al focus non devono coprire altri controlli, né far muovere icone, titolo e data. Su touch, non dipendere dall’hover. Non far ruotare le icone.
- Defense: scudo blu, pieno solo quando il controllo è aperto; Fix: accento sulla chiave; Save: cuore rosso quando salvato. Mark Read diventa Mark Unread e viceversa. Rappresentare lo stato anche semanticamente, non soltanto con il colore.
- I segnaposti grafici non sono comandi: niente link, gestori o chiamate. Una modifica di design non deve attivarli o aggiungere capacità.
- Se disponibile e verificato, collegare all’articolo originale. Distinguere esplicitamente la homepage della testata, l’articolo e il riferimento ufficiale. Mai inventare una destinazione.
- Il badge di categoria usa lo stesso filtro e lo stesso stato della sidebar. **Clear filters** va accanto a **Filters**: azzera filtri e ricerca, non sezione o ordinamento.

## CVE, timeline e movimento

- Sulla scheda mostrare una CVE primaria secondo i dati di severità disponibili, più **+N** per le altre. Non inferire score mancanti, esposizione o compromissione. Espandere le altre CVE in riga, andando a capo se necessario, senza popup, overflow laterale o spostamenti di fonte e comandi. Mantenere i riferimenti NIST/NVD disponibili.
- Su desktop la timeline occupa tutta l’altezza disponibile, fino in fondo alla finestra. Mostrare **More days** subito dopo l’ultima tacca. Il clic avvicina e assottiglia le tacche mostrando più giorni nella stessa barra; non aggiungere giorni privi di dati verificati. La timeline non intercetta lo scroll del feed fuori dalla propria area.
- Usare transizioni brevi e prevedibili. Rispettare `prefers-reduced-motion`, focus visibile e bersagli touch da 44 px. Animare il feedback, non far saltare il layout.

## Prima di consegnare

- Verificare a 1440, 1280, 390 e 320 px. Controllare almeno una notizia ordinaria, l’Advisory in evidenza e una notizia con più CVE. Provare hover, tastiera, touch, dettaglio, cambio filtro e un archivio reale.
- Verificare che testi, link e azioni conservino il comportamento previsto e che dato visibile e stato accessibile concordino.
- Usare il branch di design e l’anteprima privata. Nessun merge, rilascio pubblico o cambio a raccolta dati, segreti e integrazioni implicito in una modifica grafica.
