package org.tinyvoca.fast

import android.app.Application
import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob

/** The app's single objects, shared by the screens and the text-to-speech service (same process). */
class App : Application() {
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    val catalog by lazy { Catalog(this) }
    val store by lazy { VoiceStore(this, catalog) }
    val dictionaries by lazy { Dictionaries(this, catalog, store) }
    val engine by lazy { Engine(this, store) }
    val settings by lazy { Settings(this, scope) }
    val speech by lazy { Speech(this, store, engine, settings) }

    override fun onCreate() {
        super.onCreate()
        Logs.start(this)
    }

    companion object {
        fun of(context: Context) = context.applicationContext as App
    }
}
