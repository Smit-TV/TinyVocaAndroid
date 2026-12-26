package org.tinyvoca.fast

import android.content.Context
import java.util.concurrent.ConcurrentHashMap

/** Writing systems, emoji and sentence splitting: what happens to text before a front end sees it. */
object TextPrep {
    /** Script names, by Unicode block (letters only), as in the Linda add-on. */
    private val RANGES: List<Triple<Int, Int, String>> = listOf(
        Triple(0x0041, 0x024F, "Latin"), Triple(0x1E00, 0x1EFF, "Latin"), Triple(0x2C60, 0x2C7F, "Latin"), Triple(0xA720, 0xA7FF, "Latin"),
        Triple(0x0370, 0x03FF, "Greek"), Triple(0x1F00, 0x1FFF, "Greek"),
        Triple(0x0400, 0x052F, "Cyrillic"), Triple(0x1C80, 0x1C8F, "Cyrillic"), Triple(0x2DE0, 0x2DFF, "Cyrillic"), Triple(0xA640, 0xA69F, "Cyrillic"),
        Triple(0x0530, 0x058F, "Armenian"), Triple(0x0590, 0x05FF, "Hebrew"), Triple(0xFB1D, 0xFB4F, "Hebrew"),
        Triple(0x0600, 0x06FF, "Arabic"), Triple(0x0750, 0x077F, "Arabic"), Triple(0x08A0, 0x08FF, "Arabic"), Triple(0xFB50, 0xFDFF, "Arabic"),
        Triple(0xFE70, 0xFEFF, "Arabic"), Triple(0x0700, 0x074F, "Syriac"), Triple(0x0780, 0x07BF, "Thaana"),
        Triple(0x0900, 0x097F, "Devanagari"), Triple(0xA8E0, 0xA8FF, "Devanagari"), Triple(0x0980, 0x09FF, "Bengali"),
        Triple(0x0A00, 0x0A7F, "Gurmukhi"), Triple(0x0A80, 0x0AFF, "Gujarati"), Triple(0x0B00, 0x0B7F, "Oriya"), Triple(0x0B80, 0x0BFF, "Tamil"),
        Triple(0x0C00, 0x0C7F, "Telugu"), Triple(0x0C80, 0x0CFF, "Kannada"), Triple(0x0D00, 0x0D7F, "Malayalam"), Triple(0x0D80, 0x0DFF, "Sinhala"),
        Triple(0x0E00, 0x0E7F, "Thai"), Triple(0x0E80, 0x0EFF, "Lao"), Triple(0x0F00, 0x0FFF, "Tibetan"), Triple(0x1000, 0x109F, "Myanmar"),
        Triple(0x10A0, 0x10FF, "Georgian"), Triple(0x1C90, 0x1CBF, "Georgian"), Triple(0x1100, 0x11FF, "Hangul"), Triple(0x3130, 0x318F, "Hangul"),
        Triple(0xAC00, 0xD7AF, "Hangul"), Triple(0x1200, 0x139F, "Ethiopic"), Triple(0x1780, 0x17FF, "Khmer"),
        Triple(0xABC0, 0xABFF, "Meetei Mayek"), Triple(0xAAE0, 0xAAFF, "Meetei Mayek"),
        Triple(0x3040, 0x30FF, "Kana"), Triple(0x31F0, 0x31FF, "Kana"), Triple(0xFF66, 0xFF9F, "Kana"),
        Triple(0x3400, 0x4DBF, "Han"), Triple(0x4E00, 0x9FFF, "Han"), Triple(0xF900, 0xFAFF, "Han"), Triple(0x20000, 0x2FA1F, "Han"),
    ).sortedBy { it.first }

    /** Not a script: Kazakh text, which is written in Cyrillic but read by a voice of its own ([kazakhWords]). */
    const val KAZAKH = "Kazakh"

    /** Languages written in each script, most likely first. */
    val SCRIPT_LANGUAGES: Map<String, List<String>> = linkedMapOf(
        "Latin" to listOf("en", "fr", "es", "de", "it", "pt", "nl", "tr", "vi", "pl", "cs", "da", "sv", "fi", "id", "sw", "lg", "uz", "mg"),
        KAZAKH to listOf("kk"),
        "Cyrillic" to listOf("ru", "uk", "be", "bg", "sr", "mk", "kk", "ky", "mn"), "Greek" to listOf("el"), "Armenian" to listOf("hy"),
        "Hebrew" to listOf("he"), "Arabic" to listOf("ar", "fa", "ur", "ckb", "ku"), "Syriac" to listOf("syr"), "Thaana" to listOf("dv"),
        "Devanagari" to listOf("hi", "mr", "ne", "sa", "sd"), "Bengali" to listOf("bn"), "Gurmukhi" to listOf("pa"), "Gujarati" to listOf("gu"),
        "Oriya" to listOf("or"), "Tamil" to listOf("ta"), "Telugu" to listOf("te"), "Kannada" to listOf("kn"), "Malayalam" to listOf("ml"),
        "Meetei Mayek" to listOf("mni"), "Sinhala" to listOf("si"), "Thai" to listOf("th"), "Lao" to listOf("lo"), "Tibetan" to listOf("bo"), "Myanmar" to listOf("my"),
        "Georgian" to listOf("ka"), "Hangul" to listOf("ko"), "Ethiopic" to listOf("am"), "Khmer" to listOf("km"), "Kana" to listOf("ja"),
        "Han" to listOf("zh", "ja"),
    )

    val SCRIPTS: List<String> get() = SCRIPT_LANGUAGES.keys.toList()

    fun scriptOfLanguage(language: String): String? =
        SCRIPT_LANGUAGES.entries.firstOrNull { language in it.value }?.key

    fun scriptOf(codePoint: Int): String? {
        if (!Character.isLetter(codePoint)) return null
        var lo = 0
        var hi = RANGES.size - 1
        while (lo <= hi) {
            val mid = (lo + hi) / 2
            val r = RANGES[mid]
            when {
                codePoint < r.first -> hi = mid - 1
                codePoint > r.second -> lo = mid + 1
                else -> return r.third
            }
        }
        return null
    }

    private fun wordScript(word: String): String? {
        var i = 0
        while (i < word.length) {
            val cp = word.codePointAt(i)
            scriptOf(cp)?.let { return it }
            i += Character.charCount(cp)
        }
        return null
    }

    private val WORD = Regex("\\S+")

    /** A word cut where its letters change alphabet; marks and digits stay with the letters before them. */
    private fun scriptParts(word: String): List<Pair<String?, String>> {
        val parts = ArrayList<Pair<String?, StringBuilder>>()
        var i = 0
        while (i < word.length) {
            val cp = word.codePointAt(i)
            val script = scriptOf(cp)
            val last = parts.lastOrNull()
            when {
                last == null -> parts += script to StringBuilder().appendCodePoint(cp)
                script == null || script == last.first -> last.second.appendCodePoint(cp)
                last.first == null -> parts[parts.lastIndex] = script to last.second.appendCodePoint(cp)
                else -> parts += script to StringBuilder().appendCodePoint(cp)
            }
            i += Character.charCount(cp)
        }
        return parts.map { it.first to it.second.toString() }
    }

    private const val KAZAKH_LETTERS = "әғқңөұүһіӘҒҚҢӨҰҮҺІ"
    /** The other languages written with "і": Belarusian and Ukrainian. */
    val HAVE_I = setOf("be", "uk")
    /** Russian words that are not Kazakh ones too (as "он", "не", "да" and "от" are). */
    private val RUSSIAN_WORDS = ("и в на что это с я как по к из за для но вы мы они она его её был была было были есть так или " +
        "уже если только привет спасибо мне меня вас нас вам нам можно нет где когда при до под над чтобы").split(' ').toSet()
    private val RUSSIAN_ENDING = Regex(".{2,}(ться|ть|ого|его|ый|ая|ые|ешь|ишь|ает|ют)")

    /**
     * For each word, whether it is Kazakh. A sentence is Kazakh when more than a third of its Cyrillic words
     * have a letter Russian lacks; one that says neither (no such letters, nothing clearly Russian) goes with
     * `byDefault` or the sentence before it. In other sentences only the words with those letters are.
     * `sharesI`: the other Cyrillic voice reads a language that has "і" too ([HAVE_I]), so "і" says nothing.
     */
    fun kazakhWords(text: String, words: List<MatchResult>, byDefault: Boolean, sharesI: Boolean = false): BooleanArray {
        fun marked(word: String) = word.any { it in KAZAKH_LETTERS && !(sharesI && it in "іІ") }
        val out = BooleanArray(words.size)
        var previous = byDefault
        var start = 0
        for (i in words.indices) {
            val last = i == words.lastIndex
            val ends = last || words[i].value.trimEnd('"', '\'', '»', '”', ')').lastOrNull().let { it != null && it in ".!?…" } ||
                '\n' in text.substring(words[i].range.last + 1, words[i + 1].range.first)
            if (!ends) continue
            val cyrillic = (start..i).filter { wordScript(words[it].value) == "Cyrillic" }
            val marked = cyrillic.count { n -> marked(words[n].value) }
            val russian = cyrillic.any { n ->
                val w = words[n].value.lowercase().trim { !it.isLetter() }
                w in RUSSIAN_WORDS || RUSSIAN_ENDING.matches(w)
            }
            val whole = when {
                cyrillic.isEmpty() -> previous
                marked * 3 > cyrillic.size && !(russian && marked * 2 < cyrillic.size) -> true
                russian -> false
                else -> byDefault || previous
            }
            for (n in cyrillic) out[n] = whole || marked(words[n].value)
            previous = whole
            start = i + 1
        }
        return out
    }

    /**
     * Mixed text as runs of one script each, as (script or null, text). Words without letters
     * (numbers, symbols) join the next word, so "2 раза" goes with the Russian and "page 2" with the
     * English; at the end of the text they join the run before them. `kazakh`: null leaves Kazakh in
     * "Cyrillic"; otherwise it is told apart as [KAZAKH], and is what unclear text is taken for or not
     * (`sharesI`: see [kazakhWords]).
     */
    fun splitByScript(text: String, kazakh: Boolean? = null, sharesI: Boolean = false, sameVoice: (String?, String?) -> Boolean): List<Pair<String?, String>> {
        val runs = ArrayList<Pair<String?, StringBuilder>>()
        val pending = StringBuilder()
        var position = 0
        val words = WORD.findAll(text).toList()
        val kazakhWords = if (kazakh != null) kazakhWords(text, words, kazakh, sharesI) else null
        for ((n, m) in words.withIndex()) {
            val before = text.substring(position, m.range.first)  // the spaces before the word
            position = m.range.last + 1
            // A word that mixes alphabets ("aа", "Wi-Фи") is split where the alphabet changes.
            for ((i, part) in scriptParts(m.value).withIndex()) {
                val piece = if (i == 0) before + part.second else part.second
                val script = if (part.first == "Cyrillic" && kazakhWords?.get(n) == true) KAZAKH else part.first
                if (script == null) {
                    pending.append(piece)
                    continue
                }
                val chunk = pending.toString() + piece
                pending.setLength(0)
                val last = runs.lastOrNull()
                if (last != null && sameVoice(last.first, script)) last.second.append(chunk)
                else runs += script to StringBuilder(if (i == 0) chunk else " $chunk")
            }
        }
        if (pending.isNotEmpty()) {
            if (runs.isNotEmpty()) runs.last().second.append(pending) else runs += null to StringBuilder(pending)
        }
        return runs.map { it.first to it.second.toString().trim() }.filter { it.second.isNotEmpty() }
    }

    /**
     * The first piece cut at its first clause mark (, ; : — ، ؛) when it is long: the model takes time in
     * proportion to the length of a piece, and the first piece is what is waited for. The mark stays with
     * the first part, so it ends as a clause, not a sentence. Short pieces are left whole.
     */
    fun splitFirstClause(pieces: List<String>, minLength: Int = 60, minPart: Int = 15): List<String> {
        val first = pieces.firstOrNull() ?: return pieces
        if (spokenLength(first) < minLength) return pieces
        var i = minPart - 1
        while (i < first.length - minPart) {
            val c = first[i]
            if ((c in ",;:—،؛") && first[i + 1].isWhitespace()) {
                // not inside a number ("1,5") and not after a single letter or initial
                if (c != ',' || !(first[i - 1].isDigit() && first.getOrNull(i + 2)?.isDigit() == true)) {
                    return listOf(first.substring(0, i + 1).trim(), first.substring(i + 1).trim()) + pieces.drop(1)
                }
            }
            i++
        }
        return pieces
    }

    private val FILE_THEN_NUMBER = Regex("""(?<!\S)(\S*[\p{L}\d]\.\p{L}[\p{L}\d]{1,4})[ \t]+(?=\d)""")
    private val TIME_THEN_NUMBER = Regex("""(?<!\S)(\d{1,2}:\d\d(?::\d\d)?)[ \t]+(?=\d+(?![\d:]))""")

    /**
     * "app-20250310.apk 31.2 MB 2025-03-10 09:40 64 downloads", as screen readers join the lines of a list: a line break
     * after the file name and after the time. They are different things, and the first is heard sooner.
     */
    fun breakList(text: String): String =
        if (spokenLength(text) < 100) text
        else TIME_THEN_NUMBER.replace(FILE_THEN_NUMBER.replace(text) { it.groupValues[1] + "\n" }) { it.groupValues[1] + "\n" }

    /** With sentence splitting off, a text is read whole, but the first line of a long one is not waited for with the others. */
    fun splitLines(text: String): List<String> {
        val pieces = splitEquations(text)
        if (pieces.size > 1 || spokenLength(text) < 100) return pieces
        val end = text.trimStart().indexOf('\n')
        if (end < 0) return pieces
        val (first, rest) = text.trimStart().let { it.substring(0, end).trim() to it.substring(end + 1).trim() }
        return if (rest.isEmpty() || rest.first().isLowerCase()) pieces else listOf(first, rest)  // a sentence that goes on
    }

    /** With sentence splitting off: not a list of equations either, they do not belong together. */
    fun splitEquations(text: String): List<String> {
        fun isEquation(line: String) = line.any { it in "=<>≤≥≠≈" } || " equals " in line
        val lines = text.lines().filter { it.isNotBlank() }
        if (lines.count(::isEquation) < 2) return listOf(text)
        val out = ArrayList<String>()
        for ((i, line) in lines.withIndex()) {
            if (i > 0 && !isEquation(line) && !isEquation(lines[i - 1])) out[out.lastIndex] += "\n" + line else out += line
        }
        return out
    }

    /** About how many letters `text` has when it is said: "7" is "seven" and "=" is "equals". */
    fun spokenLength(text: String): Int = text.sumOf { c -> if (c.isDigit()) 5L else if (c in "=+*/^<>%$€£×÷±≤≥≠") 7L else 1L }.toInt()

    /**
     * A long first piece without a clause mark, cut between two words: the model needs a second or more for it, and
     * more than twice as long for twice the text. Not beside a number, which must be heard as one, except before
     * the next number of a list ("1 B 2 A 3 C").
     */
    fun splitLongStart(pieces: List<String>, longest: Int = 160, target: Int = 90): List<String> {
        val first = pieces.firstOrNull() ?: return pieces
        if (spokenLength(first) <= longest) return pieces
        fun plain(word: String) = word.length > 1 && word.all { it.isLetter() }
        var spoken = 0
        for (i in first.indices) {
            spoken += spokenLength(first[i].toString())
            if (first[i] != ' ' || spoken < target) continue
            if (spokenLength(first.substring(i)) < 40) break
            val before = first.substring(0, i).split(' ').takeLast(2)
            val after = first.substring(i + 1).substringBefore(' ')
            val item = before.size == 2 && before[0].firstOrNull()?.isDigit() == true && before[1].singleOrNull()?.isLetter() == true &&
                after.firstOrNull()?.isDigit() == true
            if (item || spoken < longest && plain(before.last()) && plain(after))
                return listOf(first.substring(0, i), first.substring(i + 1)) + pieces.drop(1)
        }
        return pieces
    }

    /** Words that begin with the letter of "and" (و) without meaning it. */
    private val NOT_AND = ("واحد واحدة وزارة وزير وزراء وسائل وسيلة والد والدة والدي وظيفة وظائف وثيقة وثائق وجود وجوه وحدة وحدات وحده وحدها " +
        "وطني وطنية وضوح وصول وفاة وقوع وكالة ولاية ولادة وباء واجب واجبات واضح واضحة واسع واسعة").split(' ').toSet()
    private val SHORT_AND = "ولا وهو وهي وهم وقد ومن وما ولم ولن وأن وإن وان وفي وعن ومع وكل ولو".split(' ').toSet()

    /** Arabic words that belong to the one after them. */
    private val LEANING = ("ما لا لم لن في من على إلى الى عن أن إن ان أو ثم قد كل مع بين هذا هذه ذلك تلك هو هي كان كانت الذي التي الذين كيف بعض " +
        "غير عند عندما قبل بعد حتى دون لكن لأن أي يا هل سوف منذ خلال ولا وما ولم ولن وفي ومن وعن ومع وقد وهو وهي وأن وإن وكل").split(' ').toSet()

    private fun isAnd(word: String) = word in SHORT_AND || word.length > 3 && word[0] == 'و' && word !in NOT_AND

    /**
     * Arabic is given its vowels before it is said, a whole piece at once, and is often written without marks: a long
     * piece is cut, best before "and" (و), where a speaker takes breath too. With `start` the first part is short, for it
     * is waited for; each of the others is ready while the one before it is heard. Not beside a number.
     */
    fun splitArabic(pieces: List<String>, start: Boolean): List<String> {
        var wanted = if (start) 50 else 150
        return pieces.flatMap { piece ->
            val out = ArrayList<String>()
            var rest = piece
            while (rest.length > wanted * 4 / 3) {
                val cuts = rest.indices.filter { i ->
                    rest[i] == ' ' && i >= wanted * 3 / 5 && i <= wanted * 5 / 3 && rest.length - i > 25 &&
                        rest.substring(0, i).substringAfterLast(' ').let { w -> w.length > 1 && w !in LEANING && w.none { it.isDigit() } } &&
                        rest.substring(i + 1).substringBefore(' ').let { w -> w.length > 1 && w != "جدا" && w != "جداً" && w.none { it.isDigit() } }
                }
                fun near(among: List<Int>) = among.minByOrNull { kotlin.math.abs(it - wanted) }
                val cut = near(cuts.filter { i -> rest.substring(i + 1).substringBefore(' ').let(::isAnd) })
                    ?: near(cuts) ?: break
                out += rest.substring(0, cut).trim()
                rest = rest.substring(cut + 1).trim()
                wanted = 150
            }
            wanted = 150
            out.apply { add(rest) }
        }
    }

    private val SHORT_FORMS = ("mr mrs ms dr prof st no vs ул им стр рис тел кв тыс руб коп др пр см напр проф " +
        "вул праспр просп зав пл корп вобл обл тэл стар гл гадз хв").split(' ').toSet()

    /** Is the stop at the end of `text` that of an initial or a short form ("А. С. Пушкин", "ул. Абая", "Dr. Smith")? */
    private fun endsShortForm(text: CharSequence): Boolean {
        if (!text.endsWith('.')) return false
        val word = text.dropLast(1).takeLastWhile { it.isLetter() }.toString()
        return word.length == 1 || word.lowercase() in SHORT_FORMS
    }

    /**
     * Text split after any of `symbols` (and at line breaks), so each piece is spoken as soon as it is ready.
     * A short form stays with the word it belongs to: alone, "г." is no word and "С." is hardly heard.
     */
    fun splitSentences(text: String, symbols: String): List<String> {
        val out = ArrayList<String>()
        val current = StringBuilder()
        var i = 0
        while (i < text.length) {
            val c = text[i]
            current.append(c)
            val atBreak = c == '\n' || (c in symbols && (i + 1 == text.length || text[i + 1].isWhitespace()))
            if (atBreak && !(c == '.' && i + 1 < text.length && text[i + 1] != '\n' && endsShortForm(current))) {
                // keep runs of closing marks ("?!", "...") with their sentence
                while (i + 1 < text.length && text[i + 1] in symbols) { i++; current.append(text[i]) }
                if (current.isNotBlank()) out += current.toString().trim()
                current.setLength(0)
            }
            i++
        }
        if (current.isNotBlank()) out += current.toString().trim()
        return out
    }

    // ---- letters voices do not know ----

    private const val SMALL_CAPITALS = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ"
    private const val THEIR_LETTERS = "abcdefghijklmnopqrstuvwyz"

    /**
     * Decorated letters and digits (𝓱𝓮𝓵𝓵𝓸, ｆｕｌｌ, ʜᴇʟʟᴏ, 🅗, ①, ligatures) as the plain ones they stand for: front ends
     * leave them out. Invisible marks inside words (soft hyphens, zero-width spaces) are taken out.
     */
    fun plainLetters(text: String): String {
        if (text.none { it.code == 0xAD || it.code > 0x1CFF || it in SMALL_CAPITALS }) return text
        val out = StringBuilder(text.length)
        var i = 0
        while (i < text.length) {
            val cp = text.codePointAt(i)
            i += Character.charCount(cp)
            val small = if (cp < 0x10000) SMALL_CAPITALS.indexOf(cp.toChar()) else -1
            when {
                cp == 0xAD || cp == 0x200B || cp == 0x2060 || cp == 0xFEFF -> {}
                small >= 0 && cp > 0x024F -> out.append(THEIR_LETTERS[small])
                cp in 0x2460..0x2473 -> out.append(' ').append(cp - 0x245F).append(' ')
                cp in 0x1D400..0x1D7FF || cp in 0xFF01..0xFF5E || cp in 0xFF66..0xFF9F || cp in 0xFB00..0xFB06 || cp in 0x24B6..0x24E9 ||
                    cp in 0x2100..0x214F && Character.isLetter(cp) ->
                    out.append(java.text.Normalizer.normalize(String(Character.toChars(cp)), java.text.Normalizer.Form.NFKC))
                cp in 0x1F130..0x1F149 -> out.append('A' + (cp - 0x1F130))
                cp in 0x1F150..0x1F169 -> out.append('A' + (cp - 0x1F150))
                else -> out.appendCodePoint(cp)
            }
        }
        return out.toString()
    }

    /**
     * `text` without what is written in another alphabet than `script` (a voice's own): a voice reads its own language
     * only, and an alphabet without a voice is not read. Latin letters stay, since names, addresses and units are written
     * in them everywhere, and so does a single Greek letter, a sign of mathematics (π, μ). Empty if nothing else is left.
     */
    fun ownText(text: String, script: String?): String {
        val own = if (script == KAZAKH) "Cyrillic" else script ?: return text
        fun other(at: Int): Boolean {
            val s = scriptOf(text.codePointAt(at))
            if (s == null || s == own || s == "Latin" || own == "Kana" && s == "Han") return false
            return s != "Greek" || at > 0 && scriptOf(text.codePointBefore(at)) == s ||
                text.offsetByCodePoints(at, 1).let { it < text.length && scriptOf(text.codePointAt(it)) == s }
        }
        val out = StringBuilder(text.length)
        var i = 0
        var left = false
        var leaving = false
        while (i < text.length) {
            val cp = text.codePointAt(i)
            val type = Character.getType(cp).toByte()
            val mark = type == Character.NON_SPACING_MARK || type == Character.COMBINING_SPACING_MARK || type == Character.ENCLOSING_MARK
            if (other(i) || leaving && mark) {
                if (!leaving) out.append(' ')
                leaving = true
                left = true
            } else {
                leaving = false
                out.appendCodePoint(cp)
            }
            i += Character.charCount(cp)
        }
        if (!left) return text
        // the marks around what was left out ("《》", "，") are no text of their own
        return if (out.any { it.isLetterOrDigit() || it.isSurrogate() }) out.toString().replace(Regex(" {2,}"), " ").trim() else ""
    }

    /** The words of `text` with letters of another alphabet than `script` (a voice's own). */
    fun foreignWords(text: String, script: String?): List<String> {
        val own = if (script == KAZAKH) "Cyrillic" else script
        val also = if (own == "Kana") "Han" else null  // Japanese is written in both
        return WORD.findAll(text).map { it.value.trim { c -> !c.isLetterOrDigit() } }
            .filter { w -> wordScript(w).let { it != null && it != own && it != also } }.distinct().toList()
    }

    /** `words` in `text` as `to` gives them. */
    fun replaceWords(text: String, words: Set<String>, to: (String) -> String): String =
        if (words.isEmpty()) text else WORD.replace(text) { m ->
            val word = m.value.trim { c -> !c.isLetterOrDigit() }
            if (word in words) m.value.replace(word, to(word)) else m.value
        }

    // ---- emoji ----

    private val names = ConcurrentHashMap<String, Map<String, String>>()

    /** CLDR names of emoji in `language` (English if the app has none for it). */
    fun emojiNames(context: Context, language: String): Map<String, String> = names.getOrPut(language) {
        val file = if (context.assets.list("emoji")?.contains("$language.tsv") == true) "emoji/$language.tsv" else "emoji/en.tsv"
        val map = HashMap<String, String>()
        context.assets.open(file).bufferedReader().useLines { lines ->
            for (line in lines) {
                val tab = line.indexOf('\t')
                if (tab > 0) {
                    val key = line.substring(0, tab)
                    map[key] = line.substring(tab + 1)
                }
            }
        }
        map
    }

    fun forgetOthers(language: String) { names.keys.retainAll(setOf(language)) }

    private fun isEmojiPart(cp: Int): Boolean =
        cp == 0x200D || cp == 0xFE0F || cp == 0x20E3 || cp in 0x1F3FB..0x1F3FF || cp in 0xE0020..0xE007F

    private fun looksLikeEmoji(cp: Int): Boolean =
        cp in 0x1F000..0x1FAFF || cp in 0x2600..0x27BF || cp in 0x2B00..0x2BFF || cp in 0x1F1E6..0x1F1FF

    /**
     * Emoji replaced by their names (read = true) or taken out (read = false). Signs that are not emoji (— → ≠) stay as
     * they are; those that look like emoji but have no name (✓) are taken out, or kept too if `keepSigns`.
     * Several of one emoji in a row are a mark of `repeats`.
     */
    fun emoji(context: Context, text: String, language: String, read: Boolean, keepSigns: Boolean = false, repeats: Repeats? = null): String {
        if (text.none { it.isSurrogate() || it.code in 0x2300..0x23FF || it.code in 0x2600..0x2BFF || it.code == 0xFE0F || it.code == 0x20E3 }) return text
        return emoji(text, emojiNames(context, language), read, keepSigns, repeats)
    }

    fun emoji(text: String, table: Map<String, String>, read: Boolean, keepSigns: Boolean, repeats: Repeats? = null): String {
        val longest = table.keys.maxOfOrNull { it.length } ?: 1
        val out = StringBuilder()
        var i = 0
        while (i < text.length) {
            val first = text.codePointAt(i)
            val next = if (i + Character.charCount(first) < text.length) text[i + Character.charCount(first)].code else 0
            val candidateStart = looksLikeEmoji(first) || first in 0x2300..0x23FF || first in 0x2000..0x33FF && next == 0xFE0F ||
                ((first.toChar().isDigit() || first == '#'.code || first == '*'.code) && (next == 0xFE0F || next == 0x20E3))
            if (!candidateStart) {
                out.appendCodePoint(first)
                i += Character.charCount(first)
                continue
            }
            var matched = 0
            var name: String? = null
            // longest match first; variation selectors are not in the CLDR keys
            var end = minOf(text.length, i + longest + 8)
            while (end > i) {
                val candidate = text.substring(i, end)
                val key = candidate.replace("️", "")
                if (key.isNotEmpty()) {
                    val n = table[key]
                    if (n != null) {
                        matched = end - i; name = n; break
                    }
                }
                end--
            }
            if (name != null) {
                val start = i
                i += matched
                while (i < text.length && isEmojiPart(text.codePointAt(i))) i += Character.charCount(text.codePointAt(i))
                val one = text.substring(start, i)
                var count = 1
                if (read && repeats != null && !repeats.full) while (text.startsWith(one, i) &&
                    (i + one.length == text.length || !isEmojiPart(text.codePointAt(i + one.length)))) { count++; i += one.length }
                if (count >= Repeats.EMOJI) out.append(repeats!!.mark(count, name))
                else if (read) out.append(' ').append(name).append(' ')
                continue
            }
            val cp = text.codePointAt(i)
            if (!isEmojiPart(cp) && (!looksLikeEmoji(cp) || keepSigns && cp < 0x10000)) out.appendCodePoint(cp)
            i += Character.charCount(cp)
        }
        return out.toString()
    }
}
