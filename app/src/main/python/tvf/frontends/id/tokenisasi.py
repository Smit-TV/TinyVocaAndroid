"""Normalised text to the numbers the model reads. The rules are those of tiny_voca.text, which made the training data:
punctuation, word boundaries and both ends are tokens of their own. Mirror of frontend/js/tokenisasi.mjs."""
import re
import unicodedata

TANDA = set(",.?!;:\"'()—…")
PANJANG = 160        # characters in one go. The training sentences are short, so longer ones are cut at a comma or a space
_KUTIP = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "`": "'", "´": "'", "“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
                        "–": "—", "―": "—", "[": "(", "{": "(", "]": ")", "}": ")"})


def rapikan(teks):
    teks = unicodedata.normalize("NFKC", teks).translate(_KUTIP)
    teks = re.sub(r"\.{3,}", "…", teks)
    teks = re.sub(r"-{2,}|\s-\s", "—", teks)
    return re.sub(r"\s+", " ", teks).strip()


def potongan(teks):
    """[(is punctuation, piece)]. An apostrophe inside a word, a separator between digits and a full stop between letters stay."""
    out, awal = [], 0
    for i, c in enumerate(teks):
        if c not in TANDA:
            continue
        kiri, kanan = teks[i - 1] if i else "", teks[i + 1] if i + 1 < len(teks) else ""
        if (c == "'" and kiri.isalnum() and kanan.isalnum()) or (c in ".,:" and kiri.isdigit() and kanan.isdigit()) or (
                c == "." and kiri.isalpha() and kanan.isalpha()):
            continue
        if teks[awal:i].strip():
            out.append((False, teks[awal:i].strip()))
        out.append((True, c))
        awal = i + 1
    if teks[awal:].strip():
        out.append((False, teks[awal:].strip()))
    return out


def token(teks, kata, simbol):
    """(ids, stress) of one sentence. `kata` turns a piece into words of (phone, stress), `simbol` is the model's symbol list."""
    nomor = {s: i for i, s in enumerate(simbol)}
    urut, tekanan, bunyi = ["<bos>"], [0], False
    for tanda, isi in potongan(rapikan(teks)):
        if tanda:
            if urut[-1] != isi:
                urut.append(isi)
                tekanan.append(0)
            continue
        for w in kata(isi):
            if urut[-1] not in TANDA and urut[-1] != "<bos>":
                urut.append("<sp>")
                tekanan.append(0)
            for fonem, t in w:
                urut.append(fonem if fonem in nomor else "<unk>")
                tekanan.append(t)
                bunyi = True
    return ([nomor[s] for s in urut] + [nomor["<eos>"]], tekanan + [0]) if bunyi else ([], [])


def kalimat(teks):
    """Sentences of a normalised text, none longer than PANJANG characters."""
    out = []
    for isi in re.split(r"(?<=[.?!…])[\"')]*\s+", teks):
        isi = isi.strip()
        while len(isi) > PANJANG:
            depan = isi[:PANJANG]
            batas = max(depan.rfind(x) + 1 for x in (", ", "; ", ": ", " — ")) or depan.rfind(" ") + 1 or PANJANG
            out.append(isi[:batas].strip())
            isi = isi[batas:].strip()
        if isi:
            out.append(isi)
    return out
