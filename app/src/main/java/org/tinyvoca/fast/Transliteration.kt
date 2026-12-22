package org.tinyvoca.fast

import android.icu.text.Transliterator
import android.os.Build
import androidx.annotation.RequiresApi
import java.util.concurrent.ConcurrentHashMap

/** Words written in another alphabet by their sound, with Android's own tables (Android 10 and later). */
object Transliteration {
    fun into(word: String, script: String?): String =
        if (Build.VERSION.SDK_INT >= 29) Icu.into(word, script) else word

    @RequiresApi(29)
    private object Icu {
        private val known by lazy { Transliterator.getAvailableIDs().toList().toSet() }
        private val made = ConcurrentHashMap<String, Transliterator>()

        fun into(word: String, script: String?): String {
            val target = when (script) {
                TextPrep.KAZAKH -> "Cyrillic"
                "Kana" -> "Katakana"
                else -> script
            }
            val id = "Any-Latin; Latin-ASCII; Lower" + if (target != null && "Latin-$target" in known) "; Latin-$target" else ""
            return runCatching { made.getOrPut(id) { Transliterator.getInstance(id) }.transliterate(word) }.getOrDefault(word)
        }
    }
}
