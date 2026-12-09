# StemBatch — Rust Stem Separator

StemBatch è un modulo sperimentale open source per separare una traccia musicale in più parti, dette *stem*. È pensato per essere usato da altre applicazioni, tra cui VoiceFollowing, oppure dalla riga di comando.

Il progetto lavora su file audio locali. Il suo obiettivo è rendere disponibili strumenti di separazione senza richiedere Python nell'esecuzione delle funzioni Rust implementate.

> **Stato del progetto:** la versione 0.6.1 offre uno specialista CPU sperimentale per modelli BS-RoFormer compatibili. La qualità dipende dal modello e dal brano: ascolta sempre il risultato. La separazione completa a cinque tracce e Mega53 su GPU sono ancora in sviluppo.

## Cosa può fare

- Separare una traccia richiesta, per esempio **chitarra** o **basso**, dal resto dell'audio usando un checkpoint compatibile scelto dall'utente.
- Leggere MP3 e produrre due MP3 a 320 kbit/s: lo strumento richiesto e il resto della traccia. WAV è disponibile su richiesta.
- Usare modelli locali nei formati `safetensors`, `.ckpt` e `.pth`, senza Python durante l'esecuzione dello specialista.
- Creare una ricevuta JSON con gli identificativi e gli hash SHA-256 dei file usati e prodotti, utile a un'applicazione che deve gestire i risultati.

Uno specialista lavora sulla traccia che gli viene fornita: per esempio, può cercare la chitarra in una traccia che contiene più strumenti. Il nome scelto per l'uscita non garantisce che il modello separi perfettamente quello strumento. Gli strumenti sovrapposti possono restare udibili o andare persi.

## Cosa serve

- Una toolchain [Rust](https://www.rust-lang.org/tools/install) per compilare il progetto.
- Un file audio locale, un **checkpoint BS-RoFormer compatibile** e il suo profilo YAML corrispondente.
- CPU e memoria sufficienti: i tempi dipendono dal modello e dal computer; una separazione può richiedere diversi minuti.

**Modelli, brani e checkpoint non sono inclusi e non vengono scaricati automaticamente.** Controlla provenienza e condizioni d'uso del modello prima di scaricarlo o usarlo: la licenza del codice di questo progetto non concede automaticamente diritti sui pesi.

## Inizia

Clona il repository ed entra nella cartella:

```bash
git clone https://github.com/tnzxpool/rust-stem-separator.git
cd rust-stem-separator
```

Compila lo specialista opzionale:

```bash
cargo build --locked --release --features specialist-bs --bin stem-specialist
```

Esegui una separazione, sostituendo i percorsi con i tuoi file:

```bash
cargo run --locked --release --features specialist-bs --bin stem-specialist -- \
  brano.mp3 modello.safetensors profilo.yaml risultati-chitarra guitar
```

La cartella di uscita **non deve esistere già**. Al termine contiene:

```text
risultati-chitarra/
├── guitar.mp3               # traccia richiesta
├── other-after-guitar.mp3   # resto della traccia
└── receipt.json             # informazioni e hash dei file
```

Per una prova breve puoi aggiungere `--seconds=10`; per ottenere WAV al posto degli MP3 aggiungi `--wav`. Queste opzioni seguono l'identificatore dello stem. Un checkpoint basso compatibile richiede il suo profilo e un identificatore coerente, ad esempio `bass`.

## Funzioni e limiti attuali

| Funzione | Stato |
| --- | --- |
| Specialista BS-RoFormer su CPU | Sperimentale; richiede checkpoint e profilo locali compatibili |
| Chitarra | Un breve estratto di prova è stato giudicato utilizzabile; verificare il proprio materiale |
| Basso | Su un estratto di prova, blocchi da 4 s con sovrapposizione migliorano inizio e finale rispetto a blocchi da 2 s; la prova ha richiesto quasi 6 minuti di CPU per 11 s audio, quindi non è una modalità base veloce |
| Separazione base a cinque tracce | In sviluppo, non ancora disponibile come profilo completo |
| Mega53 su GPU | In sviluppo, non ancora disponibile in questo modulo |
| Ripresa di un lavoro interrotto e coda | Non ancora implementate nello specialista |
| Integrazione completa con VoiceFollowing | In sviluppo |

Il vecchio separatore a sei tracce basato su Demucs/ONNX è mantenuto per diagnostica con la feature `legacy-demucs`. Non è il percorso consigliato per la qualità audio: una prova di ascolto ne ha mostrato i limiti. Le sue dipendenze e condizioni sono documentate separatamente.

## Per chi integra il modulo

La build predefinita espone `stem-module profiles`, un elenco leggibile dalle applicazioni che distingue i profili eseguibili da quelli ancora in sviluppo:

```bash
cargo run --locked --bin stem-module -- profiles
```

Per includere lo specialista nel catalogo usa la feature `specialist-bs` anche in questo comando. Il formato delle richieste e delle ricevute previste è descritto in [MODULE_CONTRACT.md](MODULE_CONTRACT.md). La CLI specialistica attuale non fornisce ancora una coda generale o la ripresa automatica dei lavori.

## Licenze e riconoscimenti

Il codice del progetto è distribuito con [licenza MIT](LICENSE). Lo specialista utilizza componenti open source, tra cui [candle-roformer](https://github.com/AlexeyShirshov/candle-roformer) e `rusty_mp3`; la documentazione delle dipendenze e delle loro licenze è in [THIRD_PARTY.md](THIRD_PARTY.md).

I diritti sui singoli modelli, pesi e brani sono distinti dalla licenza del codice. Consulta anche [MODEL_ACQUISITION.md](MODEL_ACQUISITION.md) prima di distribuire o utilizzare un modello.
