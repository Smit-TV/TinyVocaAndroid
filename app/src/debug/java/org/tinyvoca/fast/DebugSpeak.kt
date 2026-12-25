package org.tinyvoca.fast

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import java.io.File
import java.io.RandomAccessFile
import kotlin.concurrent.thread

/** Debug builds only: speak a text through the same path as the TTS service into files/debug.wav. */
class DebugSpeak : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val app = App.of(context)
        val text = intent.getStringExtra("text") ?: "Hello."
        val pending = goAsync()
        thread {
            try {
                val speech = app.speech
                val voice = speech.installedSpeakers().firstOrNull { it.id == intent.getStringExtra("voice") }
                    ?: speech.defaultVoice(intent.getStringExtra("lang") ?: "en")
                    ?: speech.installedSpeakers().first()
                val rate = intent.getStringExtra("rate")?.toFloat() ?: 1f
                val out = File(context.filesDir, "debug.wav")
                val pcm = java.io.ByteArrayOutputStream()
                val start = System.nanoTime()
                var firstMs = -1L
                // --es script Latin --es scriptVoice ID ("-" clears it)
                intent.getStringExtra("script")?.let { sc -> kotlinx.coroutines.runBlocking {
                    app.settings.setScriptVoice(sc, intent.getStringExtra("scriptVoice")?.takeIf { it != "-" }) } }
                kotlinx.coroutines.runBlocking {
                    intent.getStringExtra("own")?.let { app.settings.changeVoice(voice.id) { _ -> VoiceSettings.of(it) } }  // volume,pitch,rate
                    intent.getStringExtra("symbols")?.let { app.settings.setSymbolLevel(it) }
                    intent.getStringExtra("count")?.let { app.settings.setCountRepeats(it == "1") }
                    intent.getStringExtra("capitals")?.let { app.settings.setCapitals(it) }
                    intent.getStringExtra("capPitch")?.let { app.settings.setCapitalPitch(it.toInt()) }
                    intent.getStringExtra("abbr")?.let { app.settings.setExpandAbbreviations(it == "1") }
                    intent.getStringExtra("long")?.let { app.settings.setLongNumbers(it == "1") }
                    intent.getStringExtra("dict")?.let { app.settings.setDictionary(DictionaryEntry.listFromJson(it)) }
                    intent.getStringExtra("eq")?.let { if (it == "-") app.settings.setEqEnabled(false) else { app.settings.setEqEnabled(true); app.settings.setEqPreset(it) } }
                    intent.getStringExtra("processor")?.let { app.settings.setProcessor(it) }  // cpu, xnnpack, npu
                    // --es dictionaries "en=en-mfa,ru=ru-ruaccent+" (+: before the built-in one; "en=-": off)
                    intent.getStringExtra("dictionaries")?.split(',')?.filter { '=' in it }?.forEach { part ->
                        val (lang, value) = part.split('=', limit = 2)
                        app.settings.setDictionaryChoice(lang, if (value == "-") DictionaryChoice() else
                            DictionaryChoice(true, value.removeSuffix("+"), value.endsWith("+")))
                    }
                }
                intent.getStringExtra("method")?.let { m -> kotlinx.coroutines.runBlocking { app.settings.setSpeedMethod(m) } }
                // --es preload MS: as the TTS service does when it starts, then wait MS before speaking
                intent.getStringExtra("preload")?.let { ms -> app.engine.preload(voice); Thread.sleep(ms.toLong()) }
                Thread.sleep(200)
                speech.speak(text, voice, rate, 1f, 1f, { false }) {
                    if (firstMs < 0) firstMs = (System.nanoTime() - start) / 1_000_000
                    pcm.write(it); true
                }
                val totalMs = (System.nanoTime() - start) / 1_000_000
                writeWav(out, pcm.toByteArray())
                Log.i("TinyVocaDebug", "method=${app.settings.current.speedMethod} voice=${voice.id} first=${firstMs}ms total=${totalMs}ms audio=${pcm.size() / 48}ms -> $out")
            } catch (e: Throwable) {
                Log.e("TinyVocaDebug", "failed", e)
            } finally {
                pending.finish()
            }
        }
    }

    private fun writeWav(file: File, pcm: ByteArray) {
        RandomAccessFile(file, "rw").use { f ->
            f.setLength(0)
            fun i32(v: Int) = f.write(byteArrayOf(v.toByte(), (v shr 8).toByte(), (v shr 16).toByte(), (v shr 24).toByte()))
            fun i16(v: Int) = f.write(byteArrayOf(v.toByte(), (v shr 8).toByte()))
            f.writeBytes("RIFF"); i32(36 + pcm.size); f.writeBytes("WAVEfmt "); i32(16); i16(1); i16(1)
            i32(Engine.SAMPLE_RATE); i32(Engine.SAMPLE_RATE * 2); i16(2); i16(16); f.writeBytes("data"); i32(pcm.size)
            f.write(pcm)
        }
    }
}
