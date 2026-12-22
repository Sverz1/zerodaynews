"""English edition of reader copy. Source text and article identities stay unchanged.

The browser and this final publication step share js/reader-english.js. For new
Italian copy install ctranslate2==4.6.3 and sentencepiece==0.2.1. Only the pinned
Argos language pack is downloaded, on the first uncached translation. No article
text is included in a request. Tests can pass a translator without any network.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.request
import zipfile

ITALIAN = {"agendadigitale", "cybersecurity360", "certagid"}
REVIEW = Path(__file__).resolve().parents[1] / "js" / "reader-english.js"
PACK = "https://argos-net.com/v1/translate-it_en-1_0.argosmodel"
DIGEST = "d2dd23b8b702f612b8127f07c7a0391f5f2a8b93344e6ddc9dd93c81824e85cb"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
# Common function words and editorial verbs. Ignore quoted passages and URLs.
PARTICLES = set("""alla alle degli dei delle della del gli sul sulle sulla nel nelle nella negli
nei dai dal dalla agli con per dell nell all dall sui sugli""".split())
IT_WORDS = PARTICLES | set("""il lo la le un uno una al che sono hanno viene dopo tramite
si anche come tra nuova nuovi nuovo perché questo questa già più senza secondo
rischi sotto scoperto annuncia rapporto sicurezza attacchi utenti pubblicato dati
imprese sistemi stato stata stati da di
può sarà oggi ieri domani durante verso è su apre chiude cambia vengono""".split())
EN_WORDS = set("""the this these those from their after how being and for new announces
data users with at about has have to can will should by on are into is in its an
as over that than first what when security been of against who were under was""".split())
QUOTED = re.compile(r'https?://\S+|“[^”]*”|«[^»]*»|"[^"]*"|(?<!\w)‘[^’]*’')


def language_signals(value):
    words = re.findall(r"[^\W\d_]+", QUOTED.sub(" ", value).lower())
    return len(set(words) & IT_WORDS), len(set(words) & EN_WORDS)


def italian(value, *, minimum=3):
    """Strong evidence only outside publishers known to write in Italian."""
    hits, english = language_signals(value)
    if hits < minimum or hits <= english + 1:
        return False
    # A name such as "Università degli Studi di Roma La Sapienza" has Italian
    # particles, but no ordinary lower-case words. It is not a sentence.
    words = re.findall(r"[^\W\d_]+", QUOTED.sub(" ", value))
    return any(w.islower() and len(w) > 2 and w not in PARTICLES for w in words) or value.isupper()


def reviewed():
    content = REVIEW.read_text(encoding="utf-8").split("window.READER_ENGLISH = ", 1)[1]
    return json.loads(content.rstrip(";\n"))


def pack_path():
    root = Path.home() / ".cache" / "zerodaynews" / DIGEST
    pack = root / "italian.argosmodel"
    if pack.is_file() and hashlib.sha256(pack.read_bytes()).hexdigest() == DIGEST:
        return pack
    root.mkdir(exist_ok=True, parents=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request(PACK, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=180) as response:
                data = response.read(110_000_000)
            if hashlib.sha256(data).hexdigest() != DIGEST:
                raise ValueError("Unexpected translation pack checksum")
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as temp:
                temp.write(data)
            Path(temp.name).replace(pack)
            return pack
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))


def local_translator(pack=None):
    import ctranslate2
    import sentencepiece

    # Only model weights, vocabulary and tokeniser. No package code is loaded.
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(pack or pack_path()) as archive:
        for name in ("model/model.bin", "model/shared_vocabulary.txt", "sentencepiece.model"):
            archive.extract("it_en/" + name, work)
        folder = Path(work) / "it_en"
        sp = sentencepiece.SentencePieceProcessor(model_file=str(folder / "sentencepiece.model"))
        model = ctranslate2.Translator(str(folder / "model"), device="cpu", intra_threads=2)

    def translate(value):
        parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ú])", value.strip())
        tokens = [sp.encode(part, out_type=str) for part in parts]
        result = model.translate_batch(tokens, beam_size=4, repetition_penalty=1.1,
                                       max_input_length=0, max_decoding_length=512)
        return " ".join(sp.decode(row.hypotheses[0]).strip() for row in result)
    return translate


def localize(data, previous=None, translate=None):
    """Fill just the editorial EN fields before the existing atomic snapshot write."""
    copy = reviewed()
    cache = {item["id"]: item for item in (previous or {}).get("items", [])}
    stories = {story["id"]: story for story in (previous or {}).get("stories", [])}
    stats = {"reviewed": 0, "reused": 0, "translated": 0, "fallback": 0}
    translator_unavailable = False

    def render(source, current, approved, old, native):
        nonlocal translate, translator_unavailable
        if not source:
            return current
        if current and current != source and not italian(current):
            return current
        if approved:
            stats["reviewed"] += 1
            return approved
        if not native and not italian(source):
            return source
        if old and old != source and not italian(old):
            stats["reused"] += 1
            return old
        hits, english = language_signals(source)
        if not hits and english >= 2:
            return source
        if translate is None:
            if translator_unavailable:
                stats["fallback"] += 1
                return old or current or source
            try:
                translate = local_translator()
            except Exception as exc:
                translator_unavailable = True
                print(f"  ! translation pack unavailable, keeping source/previous English: {str(exc)[:120]}", file=sys.stderr)
                stats["fallback"] += 1
                return old or current or source
        try:
            value = translate(source).strip()
        except Exception as exc:
            print(f"  ! translation failed, keeping previous English: {str(exc)[:120]}", file=sys.stderr)
            stats["fallback"] += 1
            return old or current or source
        if not value or italian(value, minimum=2 if native and value == source else 3):
            # Do not publish untranslated Italian as EN on a translation failure.
            raise ValueError("Missing or untranslated English editorial copy")
        stats["translated"] += 1
        return value

    for item in data["items"]:
        key = item["id"]
        approved = copy["items"].get(key, {})
        old = cache.get(key, {})
        native = item.get("source") in ITALIAN
        for field in ("title", "why", "note"):
            source = item.get(field) or ""
            target = field + "_en"
            current = item.get(target)
            # The editor's original note is Italian, even on an English article.
            needs_english = native or field == "note"
            if not source or (not needs_english and not approved and not italian(current or source)):
                continue
            draft = approved.get(field)
            if field == "why" and draft and approved["revision"] != hashlib.sha256(source.encode()).hexdigest()[:16]:
                draft = None
            previous_text = old.get(target) if (source == old.get(field) and item.get("source") == old.get("source")) else None
            item[target] = render(source, current, draft, previous_text, needs_english)
    for story in data.get("stories", []):
        label = story.get("label", "")
        current = story.get("label_en")
        approved = copy["stories"].get(story["id"])
        if approved or not current or current == label or italian(current):
            old = stories.get(story["id"], {})
            cached = old.get("label_en") if old.get("label") == label else None
            story["label_en"] = render(label, current, approved, cached, True)
    return stats
