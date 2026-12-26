package org.tinyvoca.fast

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import org.tinyvoca.fast.ui.AppRoot
import org.tinyvoca.fast.ui.TinyVocaTheme

open class MainActivity : ComponentActivity() {
    protected open val startOnSettings = false
    private val model: MainViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        if (savedInstanceState == null && startOnSettings && model.stack.lastOrNull() != Screen.Settings) {
            model.open(Screen.Settings)
        }
        if (savedInstanceState == null) Battery.ask(this)  // where Android did not let the speech service ask
        setContent {
            TinyVocaTheme { AppRoot(model, onExit = { finish() }) }
        }
    }

    /** Leaving the app ends a sample; turning the phone does not. */
    override fun onStop() {
        super.onStop()
        if (!isChangingConfigurations) model.stopSample()
    }
}
