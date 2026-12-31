@file:OptIn(ExperimentalMaterial3Api::class)

package org.tinyvoca.fast.ui

import android.content.ActivityNotFoundException
import android.content.Intent
import org.tinyvoca.fast.PronunciationDictionary
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.foundation.combinedClickable
import androidx.lifecycle.compose.LifecycleStartEffect
import org.tinyvoca.fast.Logs
import org.tinyvoca.fast.Update
import android.content.Context
import android.net.Uri
import android.provider.Settings
import android.text.format.Formatter
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withLink
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.launch
import kotlin.math.roundToInt
import org.tinyvoca.fast.BuildConfig
import org.tinyvoca.fast.CapitalMode
import org.tinyvoca.fast.Catalog
import org.tinyvoca.fast.DictionaryEntry
import org.tinyvoca.fast.SettingsGroup
import org.tinyvoca.fast.SymbolLevel
import org.tinyvoca.fast.MainViewModel
import org.tinyvoca.fast.R
import org.tinyvoca.fast.Screen
import org.tinyvoca.fast.SettingsState
import org.tinyvoca.fast.TextPrep
import org.tinyvoca.fast.VoicePackage
import org.tinyvoca.fast.VoiceSearch
import org.tinyvoca.fast.VoiceSettings

@Composable
fun AppRoot(model: MainViewModel, onExit: () -> Unit) {
    val snackbar = remember { SnackbarHostState() }
    LaunchedEffect(Unit) { model.messages.collect { snackbar.showSnackbar(it) } }
    BackHandler(enabled = model.stack.size > 1) { model.back() }
    val importing by model.importing.collectAsStateWithLifecycle()
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? ->
        if (uri != null) model.import(uri)
    }
    // over the keyboard: the messages at the bottom too
    androidx.compose.foundation.layout.Box(Modifier.imePadding()) {
        when (val screen = model.stack.last()) {
            Screen.Languages -> LanguagesScreen(model, snackbar, onImport = {
                picker.launch(arrayOf("application/zip", "application/x-zip-compressed"))
            })
            is Screen.Voices -> VoicesScreen(model, snackbar, screen.locale)
            Screen.Search -> SearchScreen(model, snackbar)
            is Screen.Voice -> VoiceScreen(model, snackbar, screen.packageId)
            Screen.Settings -> SettingsScreen(model, snackbar)
            is Screen.SettingsPage -> SettingsPageScreen(model, snackbar, screen.group)
            Screen.Dictionary -> DictionaryScreen(model, snackbar)
            Screen.Dictionaries -> DictionariesScreen(model, snackbar)
            is Screen.LanguageDictionaries -> LanguageDictionariesScreen(model, snackbar, screen.language)
            Screen.Symbols -> SymbolsScreen(model, snackbar)
            Screen.About -> AboutScreen(model, snackbar)
            Screen.Logs -> LogsScreen(model, snackbar)
        }
    }
    val update by model.update.collectAsStateWithLifecycle()
    update?.let { UpdateDialog(model, it) }
    if (importing) {
        AlertDialog(
            onDismissRequest = {},
            confirmButton = {},
            title = { Text(stringResource(R.string.importing)) },
            text = {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    CircularProgressIndicator(Modifier.size(24.dp))
                    Spacer(Modifier.width(16.dp))
                    Text(stringResource(R.string.importing_text))
                }
            },
        )
    }
}

@Composable
private fun UpdateDialog(model: MainViewModel, update: Update) {
    val context = LocalContext.current
    AlertDialog(
        onDismissRequest = { model.closeUpdate(later = true) },
        title = { Text(stringResource(R.string.update_title, update.version)) },
        text = { Text(stringResource(R.string.update_text, BuildConfig.VERSION_NAME)) },
        confirmButton = {
            TextButton(onClick = {
                model.closeUpdate(later = false)
                context.browse(update.page)
            }) { Text(stringResource(R.string.update_open)) }
        },
        dismissButton = { TextButton(onClick = { model.closeUpdate(later = true) }) { Text(stringResource(R.string.update_later)) } },
    )
}

private fun Context.browse(url: String) {
    try {
        startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
    } catch (e: ActivityNotFoundException) {
        Logs.problem("No app opens web pages", e)
    }
}

@Composable
private fun BackButton(model: MainViewModel) {
    IconButton(onClick = { model.back() }) {
        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = stringResource(R.string.back))
    }
}

@Composable
private fun Title(text: String) {
    Text(text, modifier = Modifier.semantics { heading() })
}

// ---- languages ----

@Composable
private fun LanguagesScreen(model: MainViewModel, snackbar: SnackbarHostState, onImport: () -> Unit) {
    val version by model.catalogVersion.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    var menu by remember { mutableStateOf(false) }
    var removing by remember { mutableStateOf<Pair<String, List<VoicePackage>>?>(null) }
    LifecycleStartEffect(Unit) {
        model.checkForUpdates(asked = false)
        onStopOrDispose {}
    }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Title(stringResource(R.string.app_name)) },
                actions = {
                    IconButton(onClick = { model.openSearch() }) {
                        Icon(Icons.Filled.Search, contentDescription = stringResource(R.string.search))
                    }
                    Box {
                        IconButton(onClick = { menu = true }) {
                            Icon(Icons.Filled.MoreVert, contentDescription = stringResource(R.string.more_options))
                        }
                        DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                            DropdownMenuItem(text = { Text(stringResource(R.string.settings)) },
                                onClick = { menu = false; model.open(Screen.Settings) })
                            DropdownMenuItem(text = { Text(stringResource(R.string.import_voice)) },
                                onClick = { menu = false; onImport() })
                            DropdownMenuItem(text = { Text(stringResource(R.string.logs)) },
                                onClick = { menu = false; model.open(Screen.Logs) })
                            DropdownMenuItem(text = { Text(stringResource(R.string.about)) },
                                onClick = { menu = false; model.open(Screen.About) })
                        }
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        val languages = remember(version, installed) { model.languages(installed) }
        LazyColumn(Modifier.fillMaxSize().padding(padding)) {
            items(languages, key = { it.first }) { (locale, name) ->
                val voices = remember(version, locale) { model.packages(locale) }
                val here = voices.filter { it.id in installed }
                val speakers = voices.sumOf { it.speakers.size }
                ListItem(
                    headlineContent = { Text(name) },
                    supportingContent = {
                        Text(pluralStringResource(R.plurals.installed_count, speakers, here.sumOf { it.speakers.size }, speakers) + ", " +
                            pluralStringResource(R.plurals.packages, here.size, here.size))
                    },
                    modifier = Modifier.combinedClickable(role = Role.Button, onLongClickLabel = stringResource(R.string.remove_all_voices),
                        onLongClick = { if (here.isEmpty()) model.say(R.string.no_voices_installed) else removing = name to here }) { model.open(Screen.Voices(locale)) },
                )
            }
        }
    }
    removing?.let { (name, voices) ->
        ConfirmDialog(stringResource(R.string.remove_language_voices, name), stringResource(R.string.remove_language_voices_text),
            stringResource(R.string.remove_all), onDismiss = { removing = null }) { model.uninstall(voices, name) }
    }
}

// ---- voices of a language ----

@Composable
private fun VoicesScreen(model: MainViewModel, snackbar: SnackbarHostState, locale: String) {
    val version by model.catalogVersion.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    val s by model.settings.collectAsStateWithLifecycle()
    val (here, others) = remember(version, locale, installed) { model.packages(locale).partition { it.id in installed } }
    val scripts = remember(version, locale) { model.packages(locale).firstOrNull()?.let { TextPrep.scriptsOfLanguage(it.language) }.orEmpty() }
    val lists = listOf(stringResource(R.string.installed_voices) to here, stringResource(R.string.available_voices) to others)
    Scaffold(
        topBar = { TopAppBar(title = { Title(Catalog.displayName(locale)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            // stays in its place while the list below scrolls; it scrolls itself where large letters would leave the list no room
            Column(Modifier.heightIn(max = LocalConfiguration.current.screenHeightDp.dp * 0.4f).verticalScroll(rememberScrollState())) {
                for (script in scripts) DefaultVoiceRow(model, s, installed, script)
            }
            HorizontalDivider()
            VoiceList(model, lists, Modifier.fillMaxWidth().weight(1f))
        }
    }
}

/** Voice packages with their buttons, and the questions these ask: one or more lists, each under its heading. */
@Composable
private fun VoiceList(model: MainViewModel, lists: List<Pair<String?, List<VoicePackage>>>, modifier: Modifier) {
    val installed by model.installed.collectAsStateWithLifecycle()
    val downloads by model.downloads.collectAsStateWithLifecycle()
    val playing by model.playing.collectAsStateWithLifecycle()
    var license by remember { mutableStateOf<VoicePackage?>(null) }
    var removing by remember { mutableStateOf<VoicePackage?>(null) }
    LazyColumn(modifier) {
        for ((title, packages) in lists) if (packages.isNotEmpty()) {
            if (title != null) item(key = "title $title") {
                Text(title, Modifier.fillMaxWidth().semantics { heading() }.padding(horizontal = 16.dp, vertical = 12.dp), style = MaterialTheme.typography.titleLarge)
            }
            items(packages, key = { it.id }) { p ->
                VoiceItem(
                    p = p,
                    installed = p.id in installed,
                    progress = downloads[p.id],
                    playing = playing == p.id,
                    size = model.downloadSize(p),
                    onOpen = { model.open(Screen.Voice(p.id)) },
                    onPlay = { model.playSample(p) },
                    onInstall = { if (p.license.isNotBlank()) license = p else model.install(p) },
                    onCancel = { model.cancel(p.id) },
                    onUninstall = { removing = p },
                )
                HorizontalDivider()
            }
        }
    }
    removing?.let { p ->
        ConfirmDialog(stringResource(R.string.uninstall_confirm_title, p.name), stringResource(R.string.uninstall_confirm_text),
            stringResource(R.string.uninstall), onDismiss = { removing = null }) { model.uninstall(p) }
    }
    license?.let { p ->
        AlertDialog(
            onDismissRequest = { license = null },
            title = { Text(stringResource(R.string.license_title, p.name)) },
            text = {
                Column {
                    Text(p.license, style = MaterialTheme.typography.bodyLarge)
                    if (p.repo.isNotEmpty() && p.repo != "local") {
                        Spacer(Modifier.height(8.dp))
                        Text(stringResource(R.string.license_source, if (p.repo.startsWith("github.com/")) p.repo else "huggingface.co/${p.repo}"), style = MaterialTheme.typography.bodyMedium)
                    }
                }
            },
            confirmButton = { TextButton(onClick = { license = null; model.install(p) }) { Text(stringResource(R.string.accept_install)) } },
            dismissButton = { TextButton(onClick = { license = null }) { Text(stringResource(R.string.cancel)) } },
        )
    }
}

/** "Default voice for this alphabet: Cyrillic", and the voice: a popup menu of the installed voices for that alphabet. */
@Composable
private fun DefaultVoiceRow(model: MainViewModel, s: SettingsState, installed: Set<String>, script: String) {
    val voices = remember(script, installed) { model.voicesForScript(script) }
    val chosen = voices.firstOrNull { it.id == s.scriptVoices[script] }
    val taken = remember(script, installed, s.scriptVoices, s.onlyAssigned) { model.voiceOfScript(script) }
    val none = stringResource(if (s.onlyAssigned) R.string.not_assigned else R.string.automatic)
    var open by remember { mutableStateOf(false) }
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.default_for_alphabet, scriptName(LocalContext.current, script))) },
            supportingContent = { Text(when {
                voices.isEmpty() -> stringResource(R.string.no_voice_for_script)
                chosen != null -> chosen.name
                taken != null -> "$none: ${taken.name}"
                else -> none
            }) },
            modifier = Modifier.clickable(enabled = voices.isNotEmpty(), role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (v in listOf(null) + voices) DropdownMenuItem(
                text = { Text(v?.name ?: none) },
                leadingIcon = if (v == chosen) { { Icon(Icons.Filled.Check, contentDescription = null) } } else null,
                onClick = { open = false; if (v == null) model.setScriptVoice(script, null) else model.setDefaultVoice(v, script, true) },
                modifier = Modifier.semantics { if (v == chosen) selected = true },
            )
        }
    }
}

// ---- search ----

@Composable
private fun SearchScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val version by model.catalogVersion.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    val search = remember(version) { VoiceSearch(model.app.catalog.packages.values) }
    val languages = remember(version, installed) { model.languages(installed) }
    val filter = model.filter
    val found = remember(search, filter, if (filter.installed) installed else null) { search.find(filter, installed) }
    val edit = remember { FocusRequester() }
    val keyboard = LocalSoftwareKeyboardController.current
    LaunchedEffect(Unit) {
        if (model.searchOpened) { model.searchOpened = false; edit.requestFocus() }
    }
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.search)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            OutlinedTextField(
                value = filter.query,
                onValueChange = { model.filter = model.filter.copy(query = it) },
                label = { Text(stringResource(R.string.search_hint)) },
                singleLine = true,
                keyboardOptions = KeyboardOptions(autoCorrectEnabled = false, imeAction = ImeAction.Search),
                keyboardActions = KeyboardActions(onSearch = { keyboard?.hide() }),
                trailingIcon = if (filter.query.isEmpty()) null else {
                    {
                        IconButton(onClick = { model.filter = model.filter.copy(query = ""); edit.requestFocus() }) {
                            Icon(Icons.Filled.Close, contentDescription = stringResource(R.string.search_clear))
                        }
                    }
                },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp).focusRequester(edit),
            )
            FlowRow(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp),
                itemVerticalAlignment = Alignment.CenterVertically) {
                val all = stringResource(R.string.filter_all)
                val both = stringResource(R.string.filter_both)
                FilterButton(R.string.filter_language, filter.locale, listOf(null to all) + languages) { model.filter = model.filter.copy(locale = it) }
                FilterButton(R.string.filter_gender, filter.gender, search.genders.map { it to genderName(it) } + (null to both)) {
                    model.filter = model.filter.copy(gender = it)
                }
                Row(
                    Modifier.toggleable(value = filter.installed, role = Role.Checkbox) { model.filter = model.filter.copy(installed = it) }
                        .heightIn(min = 48.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    androidx.compose.material3.Checkbox(checked = filter.installed, onCheckedChange = null)
                    Spacer(Modifier.width(8.dp))
                    Text(stringResource(R.string.installed))
                }
            }
            // said again when the results change
            Text(stringResource(R.string.search_found, found.sumOf { it.second }, found.size),
                Modifier.padding(horizontal = 16.dp, vertical = 8.dp).semantics { liveRegion = LiveRegionMode.Polite })
            key(filter) { VoiceList(model, remember(found) { listOf(null to found.map { it.first }) }, Modifier.fillMaxSize()) }  // new results are shown from the first
        }
    }
}

/** "Language: All": a button with a popup menu of the values; null is any. */
@Composable
private fun FilterButton(title: Int, current: String?, options: List<Pair<String?, String>>, onChoose: (String?) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        OutlinedButton(onClick = { open = true }) { Text(stringResource(title, options.firstOrNull { it.first == current }?.second ?: "")) }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for ((value, name) in options) DropdownMenuItem(
                text = { Text(name) },
                leadingIcon = if (value == current) { { Icon(Icons.Filled.Check, contentDescription = null) } } else null,
                onClick = { open = false; onChoose(value) },
                modifier = Modifier.semantics { if (value == current) selected = true },
            )
        }
    }
}

@Composable
private fun genderName(gender: String): String = stringResource(when (VoiceSearch.gender(gender)) {
    "female" -> R.string.female
    "male" -> R.string.male
    "neutral" -> R.string.gender_neutral
    else -> R.string.gender_unknown
})

@Composable
private fun VoiceItem(
    p: VoicePackage, installed: Boolean, progress: Float?, playing: Boolean, size: Long,
    onOpen: () -> Unit, onPlay: () -> Unit, onInstall: () -> Unit, onCancel: () -> Unit, onUninstall: () -> Unit,
) {
    val context = LocalContext.current
    val genders = p.genders.map { genderName(it) }.joinToString(", ")
    val sizeText = Formatter.formatShortFileSize(context, size)
    val speakers = pluralStringResource(R.plurals.speakers, p.speakers.size, p.speakers.size)
    val status = when {
        progress != null -> stringResource(R.string.downloading_percent, (progress * 100).toInt())
        installed -> stringResource(R.string.installed)
        else -> stringResource(R.string.not_installed)
    }
    Column(Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 8.dp, bottom = 8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(
                Modifier.weight(1f).clickable(role = Role.Button, onClick = onOpen).semantics(mergeDescendants = true) { stateDescription = status },
            ) {
                Text(p.name, style = MaterialTheme.typography.titleMedium)
                Text("$genders · $sizeText · $speakers", style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            IconButton(onClick = onPlay) {
                Icon(if (playing) Icons.Filled.Close else Icons.Filled.PlayArrow,
                    contentDescription = stringResource(if (playing) R.string.stop_sample else R.string.play_sample, p.name))
            }
            when {
                progress != null -> OutlinedButton(onClick = onCancel, modifier = Modifier.semantics {
                    contentDescription = "${context.getString(R.string.cancel)}: ${p.name}"
                }) { Text(stringResource(R.string.cancel)) }
                installed -> OutlinedButton(onClick = onUninstall, modifier = Modifier.semantics {
                    contentDescription = context.getString(R.string.uninstall_named, p.name)
                }) {
                    Icon(Icons.Filled.Delete, contentDescription = null, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(4.dp))
                    Text(stringResource(R.string.uninstall))
                }
                else -> Button(onClick = onInstall, modifier = Modifier.semantics {
                    contentDescription = context.getString(R.string.install_named, p.name)
                }) { Text(stringResource(R.string.install)) }
            }
        }
        if (progress != null) {
            androidx.compose.material3.LinearProgressIndicator(
                progress = { progress },
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp, end = 8.dp)
                    .semantics { liveRegion = LiveRegionMode.Polite },
            )
        }
    }
}

// ---- one voice ----

@Composable
private fun VoiceScreen(model: MainViewModel, snackbar: SnackbarHostState, packageId: String) {
    val context = LocalContext.current
    val s by model.settings.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    val downloads by model.downloads.collectAsStateWithLifecycle()
    val p = remember(packageId) { model.app.catalog.packages[packageId] } ?: return
    val language = p.language
    // the voice in use is shown first
    var speaker by remember(packageId) { mutableStateOf(p.speakers.firstOrNull { it.id == model.readerOf(language)?.id } ?: p.speakers.first()) }
    val script = TextPrep.scriptOfLanguage(language)
    val here = speaker.packageId in installed
    val own = s.voice(speaker.id)
    val reader = remember(s.scriptVoices, s.onlyAssigned, installed) { model.readerOf(language) }
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.voice_settings)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).verticalScroll(rememberScrollState())) {
            if (!here) Text(stringResource(R.string.not_installed), Modifier.padding(horizontal = 16.dp, vertical = 8.dp))
            SpeakerRow(p.speakers, speaker) { speaker = it }
            val ui = context.resources.configuration.locales[0]
            ListItem(
                headlineContent = { Text(stringResource(R.string.default_voice_for, java.util.Locale.forLanguageTag(language).getDisplayLanguage(ui))) },
                supportingContent = { Text(reader?.name ?: stringResource(R.string.no_voices_installed)) },
                modifier = Modifier.semantics(mergeDescendants = true) {},
            )
            key(speaker.id) {
                PercentSlider(stringResource(R.string.voice_volume), own.volume, VoiceSettings.VOLUME) { v -> model.changeVoice(speaker) { it.copy(volume = v) } }
                PercentSlider(stringResource(R.string.voice_pitch), own.pitch, VoiceSettings.PITCH) { v -> model.changeVoice(speaker) { it.copy(pitch = v) } }
                if (p.takesInflection) PercentSlider(stringResource(R.string.voice_inflection), own.inflection, VoiceSettings.INFLECTION) { v -> model.changeVoice(speaker) { it.copy(inflection = v) } }
                PercentSlider(stringResource(R.string.voice_rate), own.rate, VoiceSettings.RATE) { v -> model.changeVoice(speaker) { it.copy(rate = v) } }
            }
            val vocos = model.app.catalog.packages[org.tinyvoca.fast.Engine.VOCOS]
            if (vocos != null && p.takesVocos) {
                val progress = downloads[vocos.id]
                val on = s.usesVocos(speaker.id) && (vocos.id in installed || progress != null)
                val free = here && !s.vocosForAll
                val note = stringResource(if (s.vocosForAll) R.string.vocos_all_on else R.string.vocos_note) + if (vocos.id in installed) "" else " " +
                    stringResource(R.string.vocos_download, Formatter.formatShortFileSize(context, vocos.size))
                ListItem(
                    headlineContent = { Text(stringResource(R.string.vocos)) },
                    supportingContent = {
                        Column {
                            Text(note)
                            if (progress != null) Text(stringResource(R.string.downloading_percent, (progress * 100).toInt()))
                        }
                    },
                    leadingContent = { androidx.compose.material3.Checkbox(checked = on, onCheckedChange = null, enabled = free) },
                    modifier = Modifier.toggleable(value = on, enabled = free, role = Role.Checkbox) { model.setVocos(speaker, it) },
                )
            }
            if (script != null) {
                val chosen = s.scriptVoices[script] == speaker.id  // not where the app only takes it by itself: that could not be unchecked
                ListItem(
                    headlineContent = { Text(stringResource(R.string.default_for_alphabet, scriptName(context, script))) },
                    leadingContent = { androidx.compose.material3.Checkbox(checked = chosen, onCheckedChange = null, enabled = here) },
                    modifier = Modifier.toggleable(value = chosen, enabled = here, role = Role.Checkbox) { model.setDefaultVoice(speaker, script, it) },
                )
            }
            Row(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(enabled = here, onClick = { model.tryVoice(speaker) }) { Text(stringResource(R.string.try_capital)) }
                OutlinedButton(enabled = own != VoiceSettings(vocos = own.vocos), onClick = { model.changeVoice(speaker) { VoiceSettings(vocos = it.vocos) } }) {
                    Text(stringResource(R.string.voice_reset))
                }
            }
        }
    }
}

/** "Voice: name": a popup menu of the package's voices, where it has several. */
@Composable
private fun SpeakerRow(speakers: List<org.tinyvoca.fast.Speaker>, current: org.tinyvoca.fast.Speaker, onChoose: (org.tinyvoca.fast.Speaker) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.voice_choose)) },
            supportingContent = { Text(current.name) },
            modifier = if (speakers.size > 1) Modifier.clickable(role = Role.DropdownList) { open = true } else Modifier.semantics(mergeDescendants = true) {},
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (v in speakers) DropdownMenuItem(text = { Text(v.name) }, onClick = { open = false; onChoose(v) })
        }
    }
}

/** Steps of 5 percent; moves while dragged, and is saved when let go. */
@Composable
private fun PercentSlider(title: String, percent: Int, range: IntRange, onChange: (Int) -> Unit) {
    val locale = LocalContext.current.resources.configuration.locales[0]
    var value by remember(percent) { mutableStateOf(percent.toFloat()) }
    val now = (value / 5).roundToInt() * 5
    val text = remember(now, locale) { java.text.NumberFormat.getPercentInstance(locale).format(now / 100.0) }
    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
        // the slider says both itself
        Row(Modifier.clearAndSetSemantics {}) {
            Text(title, Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
            Text(text, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        androidx.compose.material3.Slider(
            value = value, onValueChange = { value = it }, onValueChangeFinished = { onChange((value / 5).roundToInt() * 5) },
            valueRange = range.first.toFloat()..range.last.toFloat(), steps = (range.last - range.first) / 5 - 1,
            modifier = Modifier.semantics { contentDescription = title; stateDescription = text },
        )
    }
}

/** Steps of [org.tinyvoca.fast.Detector.SURENESS]: 50, 55 to 95 and 99 percent. */
@Composable
private fun SurenessSlider(title: String, percent: Int, enabled: Boolean, onChange: (Int) -> Unit) {
    val steps = org.tinyvoca.fast.Detector.SURENESS
    val locale = LocalContext.current.resources.configuration.locales[0]
    var value by remember(percent) { mutableStateOf(steps.indices.minBy { kotlin.math.abs(steps[it] - percent) }.toFloat()) }
    val now = steps[value.roundToInt()]
    val text = remember(now, locale) { java.text.NumberFormat.getPercentInstance(locale).format(now / 100.0) }
    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
        // the slider says both itself
        Row(Modifier.clearAndSetSemantics {}) {
            Text(title, Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
            Text(text, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        androidx.compose.material3.Slider(
            value = value, onValueChange = { value = it }, onValueChangeFinished = { onChange(steps[value.roundToInt()]) }, enabled = enabled,
            valueRange = 0f..steps.lastIndex.toFloat(), steps = steps.size - 2,
            modifier = Modifier.semantics { contentDescription = title; stateDescription = text },
        )
    }
}

// ---- settings ----

@Composable
private fun SettingsScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.settings)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        LazyColumn(Modifier.fillMaxSize().padding(padding)) {
            val groups = listOf(
                Triple(SettingsGroup.VOICES, R.string.settings_voices, R.string.settings_voices_summary),
                Triple(SettingsGroup.READING, R.string.settings_reading, R.string.settings_reading_summary),
                Triple(null, R.string.settings_pronunciation, R.string.settings_pronunciation_summary),
                Triple(SettingsGroup.SOUND, R.string.settings_sound, R.string.settings_sound_summary),
                Triple(SettingsGroup.SPEED, R.string.settings_speed, R.string.settings_speed_summary),
                Triple(SettingsGroup.SYSTEM, R.string.settings_system, R.string.settings_system_summary),
            )
            items(groups, key = { it.first ?: "dictionaries" }) { (group, title, summary) ->
                ListItem(
                    headlineContent = { Text(stringResource(title)) },
                    supportingContent = { Text(stringResource(summary)) },
                    modifier = Modifier.clickable(role = Role.Button) { model.open(if (group == null) Screen.Dictionaries else Screen.SettingsPage(group)) },
                )
            }
        }
    }
}

@Composable
private fun SettingsPageScreen(model: MainViewModel, snackbar: SnackbarHostState, group: SettingsGroup) {
    val title = stringResource(when (group) {
        SettingsGroup.VOICES -> R.string.settings_voices; SettingsGroup.READING -> R.string.settings_reading
        SettingsGroup.SOUND -> R.string.settings_sound
        SettingsGroup.SPEED -> R.string.settings_speed; SettingsGroup.SYSTEM -> R.string.settings_system
    })
    Scaffold(
        topBar = { TopAppBar(title = { Title(title) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Box(Modifier.fillMaxSize().padding(padding)) {
            when (group) {
                SettingsGroup.VOICES -> VoicesSettings(model)
                SettingsGroup.READING -> ReadingSettings(model)
                SettingsGroup.SOUND -> SoundSettings(model)
                SettingsGroup.SPEED -> SpeedSettings(model)
                SettingsGroup.SYSTEM -> SystemSettings(model)
            }
        }
    }
}

@Composable
private fun VoicesSettings(model: MainViewModel) {
    val context = LocalContext.current
    val downloads by model.downloads.collectAsStateWithLifecycle()
    val s by model.settings.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    LazyColumn(Modifier.fillMaxSize()) {
        item {
            SwitchRow(stringResource(R.string.auto_switch), stringResource(R.string.auto_switch_summary), s.autoSwitch) {
                model.setAutoSwitch(it)
            }
        }
        item {
            SwitchRow(stringResource(R.string.only_assigned), stringResource(R.string.only_assigned_summary), s.onlyAssigned) {
                model.setOnlyAssigned(it)
            }
        }
        val scripts = listOf("Cyrillic", "Latin") + s.extraScripts
        items(scripts, key = { "script-$it" }) { script ->
            key(installed) {
                Column {
                    ScriptVoiceRow(model, s, script, removable = script in s.extraScripts)
                    val voices = model.voicesForScript(script)
                    if (voices.isNotEmpty()) PartVoiceRow(stringResource(R.string.letters_voice, scriptName(LocalContext.current, script)),
                        stringResource(R.string.letters_voice_same), s, voices, s.letterVoices[script].orEmpty()) { model.setLetterVoice(script, it) }
                }
            }
        }
        item { NumbersVoiceRow(model, s, scripts) }
        item {
            key(installed) {
                Column {
                    val voices = model.installedSpeakers()
                    val same = stringResource(R.string.numbers_voice_same)
                    PartVoiceRow(stringResource(R.string.emoji_voice), same, s, voices, s.emojiVoice) { model.setEmojiVoice(it) }
                    PartVoiceRow(stringResource(R.string.signs_voice), same, s, voices, s.symbolsVoice) { model.setSymbolsVoice(it) }
                }
            }
        }
        item {
            key(installed) {
                Column {
                    val detector = org.tinyvoca.fast.Detector.PACKAGE
                    val progress = downloads[detector.id]
                    val on = s.detectLanguages && (detector.id in installed || progress != null)
                    val note = stringResource(R.string.detect_languages_summary) + (if (detector.id in installed) "" else " " +
                        stringResource(R.string.vocos_download, Formatter.formatShortFileSize(context, detector.size))) +
                        (if (progress != null) " " + stringResource(R.string.downloading_percent, (progress * 100).toInt()) else "")
                    SwitchRow(stringResource(R.string.detect_languages), note, on, enabled = s.autoSwitch) { model.setDetectLanguages(it) }
                    if (on) {
                        SurenessSlider(stringResource(R.string.detect_words), s.detectWords, s.autoSwitch) { model.setDetectWords(it) }
                        SurenessSlider(stringResource(R.string.detect_texts), s.detectTexts, s.autoSwitch) { model.setDetectTexts(it) }
                        Text(stringResource(R.string.detect_sure_summary), Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
                            style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (on) for (language in remember(s, installed) { model.detectedLanguages() }) LanguageVoiceRow(model, s, language)
                }
            }
        }
        item { AddScriptRow(enabled = s.autoSwitch, available = TextPrep.SCRIPTS - scripts.toSet()) { model.addScript(it) } }
    }
}

@Composable
private fun ReadingSettings(model: MainViewModel) {
    val s by model.settings.collectAsStateWithLifecycle()
    val context = LocalContext.current
    LazyColumn(Modifier.fillMaxSize()) {
        item {
            val level = SymbolLevel.of(s.symbolLevel)
            ChoiceRow(stringResource(R.string.symbols), level, SymbolLevel.entries, { stringResource(it.label) },
                summary = stringResource(level.label) + ": " + stringResource(when (level) {
                    SymbolLevel.VOICE -> R.string.symbols_summary_voice; SymbolLevel.NONE -> R.string.symbols_summary_none
                    SymbolLevel.SOME -> R.string.symbols_summary_some; SymbolLevel.ALL -> R.string.symbols_summary_all
                    SymbolLevel.CHOSEN -> R.string.symbols_summary_chosen
                })) { model.setSymbolLevel(it.id) }
        }
        if (SymbolLevel.of(s.symbolLevel) == SymbolLevel.CHOSEN) item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.symbols_choose)) },
                supportingContent = { Text(chosenCount(model, s)) },
                modifier = Modifier.clickable(role = Role.Button) { model.open(Screen.Symbols) },
            )
        }
        item {
            val mode = CapitalMode.of(s.capitals)
            ChoiceRow(stringResource(R.string.capitals), mode, CapitalMode.entries, { stringResource(it.label) },
                summary = stringResource(mode.label) + ". " + stringResource(R.string.capitals_summary)) { model.setCapitals(it.id) }
        }
        item {
            // the slider moves while dragged; the setting is saved when it is let go
            var value by remember(s.capitalPitch) { mutableStateOf(s.capitalPitch.toFloat()) }
            val enabled = CapitalMode.of(s.capitals) == CapitalMode.PITCH
            val valueText = stringResource(R.string.capital_pitch_value, value.toInt())
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(stringResource(R.string.capital_pitch), style = MaterialTheme.typography.bodyLarge)
                        Text(valueText, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    TextButton(enabled = enabled, onClick = {
                        val ru = context.resources.configuration.locales[0].language == "ru"
                        model.tryOut(if (ru) "Б" else "B")
                    }) { Text(stringResource(R.string.try_capital)) }
                }
                androidx.compose.material3.Slider(
                    value = value, onValueChange = { value = it }, onValueChangeFinished = { model.setCapitalPitch(value.toInt()) },
                    valueRange = 0f..100f, steps = 19, enabled = enabled,
                    modifier = Modifier.semantics { contentDescription = context.getString(R.string.capital_pitch); stateDescription = valueText },
                )
            }
        }
        item { HorizontalDivider() }
        item {
            SwitchRow(stringResource(R.string.read_emoji), stringResource(R.string.read_emoji_summary), s.readEmoji) { model.setReadEmoji(it) }
            SwitchRow(stringResource(R.string.count_repeats), stringResource(R.string.count_repeats_summary), s.countRepeats) { model.setCountRepeats(it) }
        }
        item {
            SwitchRow(stringResource(R.string.long_numbers), stringResource(R.string.long_numbers_summary), s.longNumbers) { model.setLongNumbers(it) }
            SwitchRow(stringResource(R.string.math_reading), stringResource(R.string.math_reading_summary), s.mathReading) { model.setMathReading(it) }
        }
        item {
            ChoiceRow(stringResource(R.string.abbreviations), s.expandAbbreviations, listOf(false, true),
                { stringResource(if (it) R.string.abbreviations_full else R.string.abbreviations_as_is) },
                summary = stringResource(if (s.expandAbbreviations) R.string.abbreviations_full else R.string.abbreviations_as_is) + ": " +
                    stringResource(if (s.expandAbbreviations) R.string.abbreviations_summary_full else R.string.abbreviations_summary_as_is),
            ) { model.setExpandAbbreviations(it) }
        }
        item {
            val count = s.dictionaryEntries.size
            ListItem(
                headlineContent = { Text(stringResource(R.string.dictionary)) },
                supportingContent = { Text(if (count > 0) stringResource(R.string.dictionary_count, count) else stringResource(R.string.dictionary_summary)) },
                modifier = Modifier.clickable(role = Role.Button) { model.open(Screen.Dictionary) },
            )
        }
    }
}

@Composable
private fun SpeedSettings(model: MainViewModel) {
    val s by model.settings.collectAsStateWithLifecycle()
    var editSymbols by remember { mutableStateOf(false) }
    LazyColumn(Modifier.fillMaxSize()) {
        item { SpeedMethodRow(s.speedMethod) { model.setSpeedMethod(it) } }
        item {
            val processor = org.tinyvoca.fast.Processor.of(s.processor)
            ChoiceRow(stringResource(R.string.processor), processor, org.tinyvoca.fast.Processor.entries, { stringResource(it.label) },
                summary = stringResource(processor.label) + ": " + stringResource(processor.summary)) { model.setProcessor(it.id) }
        }
        item {
            SwitchRow(stringResource(R.string.split_sentences), stringResource(R.string.split_sentences_summary), s.splitSentences) {
                model.setSplitSentences(it)
            }
        }
        item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.split_symbols)) },
                supportingContent = { Text(s.splitSymbols.toList().joinToString(" ")) },
                modifier = Modifier.clickable(enabled = s.splitSentences, role = Role.Button) { editSymbols = true },
            )
        }
    }
    if (editSymbols) {
        var text by remember { mutableStateOf(s.splitSymbols) }
        AlertDialog(
            onDismissRequest = { editSymbols = false },
            title = { Text(stringResource(R.string.split_symbols)) },
            text = {
                Column {
                    Text(stringResource(R.string.split_symbols_hint))
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(value = text, onValueChange = { text = it.replace(" ", "") }, singleLine = true,
                        label = { Text(stringResource(R.string.split_symbols)) })
                }
            },
            confirmButton = {
                TextButton(onClick = { model.setSplitSymbols(text.ifEmpty { SettingsState.DEFAULT_SYMBOLS }); editSymbols = false }) {
                    Text(stringResource(R.string.ok))
                }
            },
            dismissButton = {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = { text = SettingsState.DEFAULT_SYMBOLS }) { Text(stringResource(R.string.reset)) }
                    TextButton(onClick = { editSymbols = false }) { Text(stringResource(R.string.cancel)) }
                }
            },
        )
    }
}

@Composable
private fun SystemSettings(model: MainViewModel) {
    val context = LocalContext.current
    val storage by model.storageVersion.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    var unrestricted by remember { mutableStateOf(model.batteryUnrestricted()) }
    androidx.lifecycle.compose.LifecycleResumeEffect(Unit) {
        unrestricted = model.batteryUnrestricted()
        onPauseOrDispose {}
    }
    var confirm by remember { mutableStateOf<String?>(null) }  // "cache" or "voices"
    val cacheSize = remember(storage) { Formatter.formatShortFileSize(context, model.cacheSize()) }
    val voicesSize = remember(storage, installed) { Formatter.formatShortFileSize(context, model.voicesSize()) }
    LazyColumn(Modifier.fillMaxSize()) {
        item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.battery)) },
                supportingContent = { Text(stringResource(if (unrestricted) R.string.battery_on else R.string.battery_off)) },
                trailingContent = { Switch(checked = unrestricted, onCheckedChange = null) },
                modifier = Modifier.toggleable(value = unrestricted, role = Role.Switch) {
                    val intent = if (!unrestricted) {
                        org.tinyvoca.fast.Battery.question(context)
                    } else Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)
                    try { context.startActivity(intent) } catch (e: ActivityNotFoundException) {
                        context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null)))
                    }
                },
            )
        }
        item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.system_tts_settings)) },
                modifier = Modifier.clickable(role = Role.Button) {
                    try {
                        context.startActivity(Intent("com.android.settings.TTS_SETTINGS").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    } catch (e: ActivityNotFoundException) {
                        context.startActivity(Intent(Settings.ACTION_SETTINGS))
                    }
                },
            )
        }
        item { HorizontalDivider() }
        item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.clear_cache)) },
                supportingContent = { Text(stringResource(R.string.clear_cache_summary, cacheSize)) },
                modifier = Modifier.clickable(role = Role.Button) { confirm = "cache" },
            )
        }
        item {
            ListItem(
                headlineContent = { Text(stringResource(R.string.remove_all_voices), color = MaterialTheme.colorScheme.error) },
                supportingContent = { Text(stringResource(R.string.remove_all_voices_summary, voicesSize)) },
                modifier = Modifier.clickable(enabled = installed.isNotEmpty(), role = Role.Button) { confirm = "voices" },
            )
        }
    }
    when (confirm) {
        "cache" -> ConfirmDialog(stringResource(R.string.clear_cache_confirm), stringResource(R.string.clear_cache_text),
            stringResource(R.string.clear), onDismiss = { confirm = null }) { model.clearCache() }
        "voices" -> ConfirmDialog(stringResource(R.string.remove_all_confirm), stringResource(R.string.remove_all_text),
            stringResource(R.string.remove_all), onDismiss = { confirm = null }) { model.removeAllVoices() }
    }
}

@Composable
private fun ConfirmDialog(title: String, text: String, action: String, onDismiss: () -> Unit, onConfirm: () -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = { Text(text) },
        confirmButton = {
            TextButton(onClick = { onDismiss(); onConfirm() }) { Text(action, color = MaterialTheme.colorScheme.error) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(stringResource(R.string.cancel)) } },
    )
}

/** A setting with a few values, chosen from a popup menu. */
@Composable
private fun <T> ChoiceRow(title: String, current: T, options: List<T>, label: @Composable (T) -> String, summary: String,
                          enabled: Boolean = true, onChoose: (T) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        ListItem(
            headlineContent = { Text(title) },
            supportingContent = { Text(summary) },
            modifier = Modifier.clickable(enabled = enabled, role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (o in options) {
                val text = label(o)
                DropdownMenuItem(
                    text = { Text(text) },
                    leadingIcon = if (o == current) { { Icon(Icons.Filled.Check, contentDescription = null) } } else null,
                    onClick = { open = false; onChoose(o) },
                    modifier = Modifier.semantics { if (o == current) stateDescription = "✓" },
                )
            }
        }
    }
}

// ---- sound: equalizer ----

@Composable
private fun SoundSettings(model: MainViewModel) {
    val s by model.settings.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val preset = org.tinyvoca.fast.Equalizer.Preset.of(s.eqPreset)
    val gains = org.tinyvoca.fast.Equalizer.gains(s)
    val downloads by model.downloads.collectAsStateWithLifecycle()
    val installed by model.installed.collectAsStateWithLifecycle()
    LazyColumn(Modifier.fillMaxSize()) {
        model.app.catalog.packages[org.tinyvoca.fast.Engine.VOCOS]?.let { vocos -> item {
            val progress = downloads[vocos.id]
            val note = stringResource(R.string.vocos_all_summary) + (if (vocos.id in installed) "" else " " +
                stringResource(R.string.vocos_download, Formatter.formatShortFileSize(context, vocos.size))) +
                (if (progress != null) " " + stringResource(R.string.downloading_percent, (progress * 100).toInt()) else "")
            SwitchRow(stringResource(R.string.vocos_all), note, s.vocosForAll && (vocos.id in installed || progress != null)) { model.setVocosForAll(it) }
        } }
        item {
            SwitchRow(stringResource(R.string.equalizer), stringResource(if (s.eqEnabled) R.string.equalizer_on else R.string.equalizer_off),
                s.eqEnabled) { model.setEqEnabled(it) }
        }
        item {
            ChoiceRow(stringResource(R.string.eq_preset), preset, org.tinyvoca.fast.Equalizer.Preset.entries, { stringResource(it.label) },
                summary = stringResource(preset.label), enabled = s.eqEnabled) { p ->
                // choosing Custom starts from the gains heard so far
                if (p == org.tinyvoca.fast.Equalizer.Preset.CUSTOM) model.setEqGains(gains) else model.setEqPreset(p.id)
            }
        }
        items(org.tinyvoca.fast.Equalizer.BANDS.size, key = { "band-$it" }) { band ->
            val hz = org.tinyvoca.fast.Equalizer.BANDS[band].toInt()
            val name = if (hz >= 1000) stringResource(R.string.eq_band_khz, hz / 1000f) else stringResource(R.string.eq_band_hz, hz)
            var value by remember(gains[band]) { mutableStateOf(gains[band].toFloat()) }
            val valueText = stringResource(R.string.eq_gain, value.toInt())
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp)) {
                Row {
                    Text(name, Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
                    Text(valueText, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                val max = org.tinyvoca.fast.Equalizer.MAX_DB.toFloat()
                androidx.compose.material3.Slider(
                    value = value, onValueChange = { value = Math.round(it).toFloat() },
                    onValueChangeFinished = { model.setEqGains(gains.copyOf().also { it[band] = value.toInt() }) },
                    valueRange = -max..max, steps = (2 * max).toInt() - 1, enabled = s.eqEnabled,
                    modifier = Modifier.semantics { contentDescription = name; stateDescription = valueText },
                )
            }
        }
        item {
            Row(Modifier.padding(horizontal = 8.dp)) {
                TextButton(enabled = s.eqEnabled && preset == org.tinyvoca.fast.Equalizer.Preset.CUSTOM,
                    onClick = { model.setEqGains(IntArray(org.tinyvoca.fast.Equalizer.BANDS.size)) }) { Text(stringResource(R.string.reset)) }
                TextButton(onClick = {
                    val sample = when (val language = context.resources.configuration.locales[0].language) {
                        "ru" -> context.getString(R.string.eq_sample_ru)
                        "en" -> context.getString(R.string.eq_sample_en)
                        else -> org.tinyvoca.fast.GetSampleText.SAMPLES[org.tinyvoca.fast.currentCode(language)] ?: context.getString(R.string.eq_sample_en)
                    }
                    model.tryOut(sample)
                }) { Text(stringResource(R.string.dictionary_test)) }
            }
        }
    }
}

// ---- extra pronunciation dictionaries ----

/** An edit field in a fixed place above a list that it narrows down, with a button that goes to it. */
@Composable
private fun SearchField(value: String, label: Int, onChange: (String) -> Unit) {
    val edit = remember { FocusRequester() }
    val keyboard = LocalSoftwareKeyboardController.current
    Row(Modifier.fillMaxWidth().padding(start = 4.dp, end = 16.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = { edit.requestFocus(); keyboard?.show() }) { Icon(Icons.Filled.Search, contentDescription = stringResource(R.string.search)) }
        OutlinedTextField(
            value = value, onValueChange = onChange, label = { Text(stringResource(label)) }, singleLine = true,
            keyboardOptions = KeyboardOptions(autoCorrectEnabled = false, imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { keyboard?.hide() }),
            trailingIcon = if (value.isEmpty()) null else {
                {
                    IconButton(onClick = { onChange(""); edit.requestFocus() }) {
                        Icon(Icons.Filled.Close, contentDescription = stringResource(R.string.search_clear))
                    }
                }
            },
            modifier = Modifier.weight(1f).focusRequester(edit),
        )
    }
}

@Composable
private fun DictionariesScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val s by model.settings.collectAsStateWithLifecycle()
    val version by model.catalogVersion.collectAsStateWithLifecycle()
    val installed by model.installedDictionaries.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var menu by remember { mutableStateOf(false) }
    var query by rememberSaveable { mutableStateOf("") }
    var removing by remember { mutableStateOf<Pair<String?, List<PronunciationDictionary>>?>(null) }  // the language, null: all
    val languages = remember(version, installed) { model.dictionaryLanguages(installed) }
    val found = remember(languages, query) { languages.filter { (locale, name) -> VoiceSearch.languageMatches(query, locale, name) } }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Title(stringResource(R.string.settings_pronunciation)) },
                navigationIcon = { BackButton(model) },
                actions = {
                    Box {
                        IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, contentDescription = stringResource(R.string.more_options)) }
                        DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                            DropdownMenuItem(text = { Text(stringResource(R.string.remove_all_dictionaries)) }, onClick = {
                                menu = false
                                val here = model.app.dictionaries.all().filter { it.id in installed }
                                if (here.isEmpty()) model.say(R.string.no_dictionaries_installed) else removing = null to here
                            })
                        }
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            SearchField(query, R.string.search_language) { query = it }
            LazyColumn(Modifier.fillMaxWidth().weight(1f)) {
                items(found, key = { it.first }) { (locale, name) ->
                    val language = locale.substringBefore('-')
                    val all = remember(version, installed, language) { model.dictionaries(language) }
                    val here = all.filter { it.id in installed }
                    val default = remember(all, installed, s.dictionaries) { model.defaultDictionary(language, s) }
                    ListItem(
                        headlineContent = { Text(name) },
                        supportingContent = {
                            Text(stringResource(R.string.dictionaries_installed, here.size, all.size) + "\n" +
                                if (!s.dictionaryChoice(language).enabled) stringResource(R.string.dictionaries_off)
                                else stringResource(R.string.dictionary_default_is, default?.displayName(context) ?: stringResource(R.string.dictionary_built_in)))
                        },
                        modifier = Modifier.combinedClickable(role = Role.Button, onLongClickLabel = stringResource(R.string.remove_all_dictionaries),
                            onLongClick = { if (here.isEmpty()) model.say(R.string.no_dictionaries_installed) else removing = name to here }) {
                            model.open(Screen.LanguageDictionaries(language))
                        },
                    )
                }
            }
        }
    }
    removing?.let { (name, which) ->
        ConfirmDialog(if (name == null) stringResource(R.string.remove_all_dictionaries_confirm) else stringResource(R.string.remove_language_dictionaries, name),
            stringResource(R.string.remove_dictionaries_text), stringResource(R.string.remove_all), onDismiss = { removing = null }) { model.removeDictionaries(which) }
    }
}

@Composable
private fun LanguageDictionariesScreen(model: MainViewModel, snackbar: SnackbarHostState, language: String) {
    val s by model.settings.collectAsStateWithLifecycle()
    val version by model.catalogVersion.collectAsStateWithLifecycle()
    val installed by model.installedDictionaries.collectAsStateWithLifecycle()
    val downloads by model.downloads.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var query by rememberSaveable { mutableStateOf("") }
    var about by remember { mutableStateOf<Pair<PronunciationDictionary, Boolean>?>(null) }  // true: it is to be installed
    var removing by remember { mutableStateOf<PronunciationDictionary?>(null) }
    val all = remember(version, installed, language) { model.dictionaries(language) }
    val default = remember(all, installed, s.dictionaries) { model.defaultDictionary(language, s) }
    Scaffold(
        topBar = { TopAppBar(title = { Title(Catalog.displayName(Catalog.defaultLocale(language))) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            SearchField(query, R.string.search_dictionaries) { query = it }
            val choice = s.dictionaryChoice(language)
            ListItem(
                headlineContent = { Text(stringResource(R.string.dictionaries_enable)) },
                trailingContent = { Switch(checked = choice.enabled, onCheckedChange = null) },
                modifier = Modifier.toggleable(value = choice.enabled, role = Role.Switch) { model.setDictionaryChoice(language, choice.copy(enabled = it)) },
            )
            HorizontalDivider()
            LazyColumn(Modifier.fillMaxWidth().weight(1f)) {
                items(all.filter { query.isBlank() || it.name.contains(query.trim(), true) || it.nameRu.contains(query.trim(), true) }, key = { it.id }) { d ->
                    val name = d.displayName(context)
                    val here = d.id in installed
                    val progress = downloads["dictionary ${d.id}"]
                    val status = when {
                        progress != null -> stringResource(R.string.downloading_percent, (progress * 100).toInt())
                        here -> stringResource(R.string.installed)
                        else -> stringResource(R.string.not_installed)
                    }
                    Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f).heightIn(min = 48.dp).clickable(role = Role.Button) { about = d to false }
                            .semantics(mergeDescendants = true) { stateDescription = status }, verticalArrangement = Arrangement.Center) {
                            Text(name, style = MaterialTheme.typography.titleMedium)
                            val use = when {
                                here && d.id in choice.off -> R.string.dictionary_not_used
                                d.id == default?.id -> R.string.dictionary_default
                                else -> null
                            }
                            if (use != null) Text(stringResource(use), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        when {
                            progress != null -> OutlinedButton(onClick = { model.cancel("dictionary ${d.id}") }, modifier = Modifier.semantics {
                                contentDescription = "${context.getString(R.string.cancel)}: $name"
                            }) { Text(stringResource(R.string.cancel)) }
                            here -> OutlinedButton(onClick = { removing = d }, modifier = Modifier.semantics {
                                contentDescription = context.getString(R.string.uninstall_named, name)
                            }) { Text(stringResource(R.string.uninstall)) }
                            else -> Button(onClick = { about = d to true }, modifier = Modifier.semantics {
                                contentDescription = context.getString(R.string.install_named, name)
                            }) { Text(stringResource(R.string.install)) }
                        }
                    }
                    HorizontalDivider()
                }
            }
        }
    }
    removing?.let { d ->
        ConfirmDialog(stringResource(R.string.uninstall_confirm_title, d.displayName(context)), stringResource(R.string.remove_dictionaries_text),
            stringResource(R.string.uninstall), onDismiss = { removing = null }) { model.removeDictionaries(listOf(d)) }
    }
    about?.let { (d, install) -> AboutDictionary(model, s, d, install, d.id in installed, d.id == default?.id) { about = null } }
}

/** What a dictionary is; for an installed one also whether it is used, and when. */
@Composable
private fun AboutDictionary(model: MainViewModel, s: SettingsState, d: PronunciationDictionary, install: Boolean, installed: Boolean, default: Boolean, onDismiss: () -> Unit) {
    val context = LocalContext.current
    val choice = s.dictionaryChoice(d.language)
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(d.displayName(context)) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text(pluralStringResource(R.plurals.pronunciation_entries, d.entries, java.text.NumberFormat.getIntegerInstance().format(d.entries)) + ", " +
                    Formatter.formatShortFileSize(context, d.size), style = MaterialTheme.typography.bodyLarge)
                Spacer(Modifier.height(8.dp))
                Text(stringResource(R.string.pronunciation_source, d.author, d.license), style = MaterialTheme.typography.bodyMedium)
                if (d.url.isNotEmpty()) Text(
                    buildAnnotatedString {
                        withLink(LinkAnnotation.Url(d.url, TextLinkStyles(SpanStyle(color = MaterialTheme.colorScheme.primary,
                            textDecoration = TextDecoration.Underline)))) { append(d.url) }
                    },
                    style = MaterialTheme.typography.bodyMedium,
                )
                if (installed) CheckRow(stringResource(R.string.dictionary_use_this), d.id !in choice.off) { on ->
                    model.setDictionaryChoice(d.language, choice.copy(off = if (on) choice.off - d.id else choice.off + d.id))
                }
                // the other kinds hold only what the built-in reading gets wrong, and are always used first
                if (installed && default && d.kind.isEmpty()) {
                    CheckRow(stringResource(R.string.pronunciation_prefer), choice.prefer) { model.setDictionaryChoice(d.language, choice.copy(prefer = it, id = d.id)) }
                }
            }
        },
        confirmButton = {
            when {
                install && !installed -> TextButton(onClick = { onDismiss(); model.installDictionary(d) }) { Text(stringResource(R.string.accept_install)) }
                installed && !default -> TextButton(onClick = { onDismiss(); model.setDictionaryChoice(d.language, choice.copy(id = d.id, off = choice.off - d.id)) }) { Text(stringResource(R.string.dictionary_use)) }
                else -> TextButton(onClick = onDismiss) { Text(stringResource(R.string.back)) }
            }
        },
        dismissButton = if (!installed && !install || installed && default) null else { { TextButton(onClick = onDismiss) { Text(stringResource(R.string.cancel)) } } },
    )
}

// ---- pronunciation dictionary ----

@Composable
private fun chosenCount(model: MainViewModel, s: SettingsState): String = stringResource(R.string.symbols_choose_count,
    (s.chosenSymbols ?: model.defaultSymbols).length + (if (s.otherSymbols) 1 else 0), model.symbolChoices.size + 1)

/** Every symbol by its name, with a switch: read or not. */
@Composable
private fun SymbolsScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val s by model.settings.collectAsStateWithLifecycle()
    val chosen = s.chosenSymbols ?: model.defaultSymbols
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.symbols_choose)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        LazyColumn(Modifier.fillMaxSize().padding(padding)) {
            item {
                // said again when one of the buttons below changes it
                Text(chosenCount(model, s), Modifier.padding(horizontal = 16.dp, vertical = 8.dp).semantics { liveRegion = LiveRegionMode.Polite })
                Row(Modifier.padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = { model.setChosenSymbols(model.symbolChoices.joinToString("") { it.first.toString() }, true) }) {
                        Text(stringResource(R.string.symbols_all))
                    }
                    TextButton(onClick = { model.setChosenSymbols("", false) }) { Text(stringResource(R.string.symbols_none)) }
                    TextButton(onClick = { model.setChosenSymbols(null, true) }) { Text(stringResource(R.string.reset)) }
                }
            }
            items(model.symbolChoices, key = { it.first.code }) { (sign, name, _) ->
                val on = sign in chosen
                ListItem(
                    headlineContent = { Text(name) },
                    leadingContent = { Text(sign.toString(), Modifier.width(24.dp).clearAndSetSemantics {}, style = MaterialTheme.typography.titleLarge) },
                    trailingContent = { Switch(checked = on, onCheckedChange = null) },
                    modifier = Modifier.toggleable(value = on, role = Role.Switch) { model.chooseSymbol(sign, it) },
                )
            }
            item { SwitchRow(stringResource(R.string.symbols_other), stringResource(R.string.symbols_other_summary), s.otherSymbols) { model.setOtherSymbols(it) } }
        }
    }
}

@Composable
private fun DictionaryScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val s by model.settings.collectAsStateWithLifecycle()
    val entries = s.dictionaryEntries
    var editing by remember { mutableStateOf<Pair<Int, DictionaryEntry>?>(null) }  // index (-1: new), entry
    var deleting by remember { mutableStateOf<Int?>(null) }
    val context = LocalContext.current
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.dictionary)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = {
            androidx.compose.material3.ExtendedFloatingActionButton(
                onClick = { editing = -1 to DictionaryEntry("", "") },
                // the extended button's text is not exposed to accessibility services: label the button itself
                modifier = Modifier.semantics { contentDescription = context.getString(R.string.dictionary_add) },
                icon = { Icon(Icons.Filled.Add, contentDescription = null) },
                text = { Text(stringResource(R.string.dictionary_add)) },
            )
        },
    ) { padding ->
        if (entries.isEmpty()) {
            Text(stringResource(R.string.dictionary_empty), Modifier.padding(padding).padding(24.dp),
                style = MaterialTheme.typography.bodyLarge)
        }
        LazyColumn(Modifier.fillMaxSize().padding(padding)) {
            items(entries.size) { i ->
                val e = entries[i]
                ListItem(
                    headlineContent = { Text("${e.from} → ${e.to}") },
                    supportingContent = {
                        val flags = listOfNotNull(
                            stringResource(R.string.dictionary_match_case).takeIf { e.matchCase },
                            stringResource(R.string.dictionary_whole_word).takeIf { e.wholeWord },
                        )
                        if (flags.isNotEmpty()) Text(flags.joinToString(" · "))
                    },
                    trailingContent = {
                        IconButton(onClick = { deleting = i }) {
                            Icon(Icons.Filled.Delete, contentDescription = context.getString(R.string.dictionary_delete, e.from))
                        }
                    },
                    modifier = Modifier.clickable(role = Role.Button) { editing = i to e },
                )
                HorizontalDivider()
            }
        }
    }
    editing?.let { (index, entry) ->
        var from by remember(index) { mutableStateOf(entry.from) }
        var to by remember(index) { mutableStateOf(entry.to) }
        var matchCase by remember(index) { mutableStateOf(entry.matchCase) }
        var wholeWord by remember(index) { mutableStateOf(entry.wholeWord) }
        AlertDialog(
            onDismissRequest = { editing = null },
            title = { Text(stringResource(if (index < 0) R.string.dictionary_add else R.string.dictionary_edit)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(value = from, onValueChange = { from = it }, singleLine = true,
                        label = { Text(stringResource(R.string.dictionary_from)) })
                    OutlinedTextField(value = to, onValueChange = { to = it }, singleLine = true,
                        label = { Text(stringResource(R.string.dictionary_to)) })
                    CheckRow(stringResource(R.string.dictionary_match_case), matchCase) { matchCase = it }
                    CheckRow(stringResource(R.string.dictionary_whole_word), wholeWord) { wholeWord = it }
                    TextButton(enabled = to.isNotBlank(), onClick = { model.tryOut(to) }) { Text(stringResource(R.string.dictionary_test)) }
                }
            },
            confirmButton = {
                TextButton(enabled = from.isNotBlank(), onClick = {
                    val e = DictionaryEntry(from.trim(), to.trim(), matchCase, wholeWord)
                    model.setDictionary(if (index < 0) entries + e else entries.toMutableList().also { it[index] = e })
                    editing = null
                }) { Text(stringResource(R.string.save)) }
            },
            dismissButton = { TextButton(onClick = { editing = null }) { Text(stringResource(R.string.cancel)) } },
        )
    }
    deleting?.let { i ->
        val e = entries.getOrNull(i)
        if (e == null) deleting = null else ConfirmDialog(stringResource(R.string.dictionary_delete, e.from) + "?", "${e.from} → ${e.to}",
            stringResource(R.string.delete), onDismiss = { deleting = null }) {
            model.setDictionary(entries.filterIndexed { j, _ -> j != i })
        }
    }
}

@Composable
private fun CheckRow(title: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().toggleable(value = checked, role = Role.Checkbox, onValueChange = onChange).padding(vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically) {
        androidx.compose.material3.Checkbox(checked = checked, onCheckedChange = null)
        Spacer(Modifier.width(8.dp))
        Text(title)
    }
}

@Composable
private fun SwitchRow(title: String, summary: String, checked: Boolean, enabled: Boolean = true, onChange: (Boolean) -> Unit) {
    ListItem(
        headlineContent = { Text(title) },
        supportingContent = { Text(summary) },
        trailingContent = { Switch(checked = checked, onCheckedChange = null, enabled = enabled) },
        modifier = Modifier.toggleable(value = checked, enabled = enabled, role = Role.Switch, onValueChange = onChange),
    )
}

/** "Cyrillic voice: Automatic" — a popup menu of the installed voices for languages in that script. */
@Composable
private fun ScriptVoiceRow(model: MainViewModel, s: SettingsState, script: String, removable: Boolean) {
    val context = LocalContext.current
    var open by remember { mutableStateOf(false) }
    val voices = model.voicesForScript(script)
    val chosen = s.scriptVoices[script]
    val none = stringResource(if (s.onlyAssigned) R.string.not_assigned else R.string.automatic)
    val current = model.speakerName(chosen)?.takeIf { voices.any { v -> v.id == chosen } } ?: none
    val title = stringResource(R.string.script_voice, scriptName(context, script))
    Box {
        ListItem(
            headlineContent = { Text(title) },
            supportingContent = { Text(if (voices.isEmpty()) stringResource(R.string.no_voice_for_script) else current) },
            trailingContent = if (removable) {
                {
                    IconButton(onClick = { model.removeScript(script) }) {
                        Icon(Icons.Filled.Delete, contentDescription = stringResource(R.string.remove_script, scriptName(context, script)))
                    }
                }
            } else null,
            modifier = Modifier.clickable(enabled = s.autoSwitch, role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            DropdownMenuItem(text = { Text(none) }, onClick = { open = false; model.setScriptVoice(script, null) })
            for (v in voices) {
                DropdownMenuItem(text = { Text(v.name) }, onClick = { open = false; model.setScriptVoice(script, v.id) })
            }
        }
    }
}

/** "Voice for numbers: Depends on voice" — or the voice of one of the alphabets above. */
@Composable
private fun NumbersVoiceRow(model: MainViewModel, s: SettingsState, scripts: List<String>) {
    val context = LocalContext.current
    var open by remember { mutableStateOf(false) }
    val same = stringResource(R.string.numbers_voice_same)
    val current = s.numbersScript
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.numbers_voice)) },
            supportingContent = {
                Text(when {
                    current.isEmpty() -> same
                    model.voicesForScript(current).isEmpty() -> scriptName(context, current) + ". " + stringResource(R.string.no_voice_for_script)
                    else -> scriptName(context, current)
                })
            },
            modifier = Modifier.clickable(enabled = s.autoSwitch, role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            DropdownMenuItem(text = { Text(same) }, onClick = { open = false; model.setNumbersScript("") })
            for (script in scripts) {
                DropdownMenuItem(text = { Text(scriptName(context, script)) }, onClick = { open = false; model.setNumbersScript(script) })
            }
        }
    }
}

/** "Voice for emoji: Depends on voice", or one of `voices`: who reads one kind of thing in every text. */
@Composable
private fun PartVoiceRow(title: String, same: String, s: SettingsState, voices: List<org.tinyvoca.fast.Speaker>, current: String, onChoose: (String) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        ListItem(
            headlineContent = { Text(title) },
            supportingContent = { Text(voices.firstOrNull { it.id == current }?.name ?: same) },
            modifier = Modifier.clickable(enabled = s.autoSwitch, role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            DropdownMenuItem(text = { Text(same) }, onClick = { open = false; onChoose("") })
            for (v in voices) DropdownMenuItem(text = { Text(v.name) }, onClick = { open = false; onChoose(v.id) })
        }
    }
}

/** "German voice: Automatic": who reads a language that shares its alphabet with others, when it is detected. */
@Composable
private fun LanguageVoiceRow(model: MainViewModel, s: SettingsState, language: String) {
    val ui = LocalContext.current.resources.configuration.locales[0]
    val name = java.util.Locale.forLanguageTag(language).getDisplayLanguage(ui).replaceFirstChar { it.titlecase(ui) }
    var open by remember { mutableStateOf(false) }
    val voices = model.installedSpeakers().filter { model.app.speech.language(it) == language }
    val automatic = stringResource(if (s.onlyAssigned) R.string.not_assigned else R.string.automatic)
    val never = stringResource(R.string.language_not_read)
    val chosen = s.languageVoices[language]
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.language_voice, name)) },
            supportingContent = { Text(if (chosen == SettingsState.NOT_READ) never else voices.firstOrNull { it.id == chosen }?.name ?: automatic) },
            modifier = Modifier.clickable(enabled = s.autoSwitch, role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            DropdownMenuItem(text = { Text(automatic) }, onClick = { open = false; model.setLanguageVoice(language, "") })
            DropdownMenuItem(text = { Text(never) }, onClick = { open = false; model.setLanguageVoice(language, SettingsState.NOT_READ) })
            for (v in voices) DropdownMenuItem(text = { Text(v.name) }, onClick = { open = false; model.setLanguageVoice(language, v.id) })
        }
    }
}

/** How speech faster than normal is made, as in the Linda add-on. */
@Composable
private fun SpeedMethodRow(current: String, onChoose: (String) -> Unit) {
    var open by remember { mutableStateOf(false) }
    val method = org.tinyvoca.fast.Speedup.Method.of(current)
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.speed_method)) },
            supportingContent = { Text(stringResource(method.label)) },
            modifier = Modifier.clickable(role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (m in org.tinyvoca.fast.Speedup.Method.entries) {
                DropdownMenuItem(text = { Text(stringResource(m.label)) }, onClick = { open = false; onChoose(m.id) })
            }
        }
    }
}

@Composable
private fun AddScriptRow(enabled: Boolean, available: List<String>, onAdd: (String) -> Unit) {
    val context = LocalContext.current
    var open by remember { mutableStateOf(false) }
    Box {
        ListItem(
            headlineContent = { Text(stringResource(R.string.add_script)) },
            supportingContent = { Text(stringResource(R.string.add_script_summary)) },
            modifier = Modifier.clickable(enabled = enabled && available.isNotEmpty(), role = Role.DropdownList) { open = true },
        )
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            for (script in available.sortedBy { scriptName(context, it) }) {
                DropdownMenuItem(text = { Text(scriptName(context, script)) }, onClick = { open = false; onAdd(script) })
            }
        }
    }
}

/** The script's name in the phone's language where Android knows it ("Cyrillic", "кириллица"). */
private fun scriptName(context: android.content.Context, script: String): String {
    if (script == TextPrep.KAZAKH) {
        val ui = context.resources.configuration.locales[0]
        return java.util.Locale.forLanguageTag("kk").getDisplayLanguage(ui).replaceFirstChar { it.titlecase(ui) }
    }
    val code = mapOf(
        "Latin" to "Latn", "Cyrillic" to "Cyrl", "Greek" to "Grek", "Armenian" to "Armn", "Hebrew" to "Hebr",
        "Arabic" to "Arab", "Syriac" to "Syrc", "Thaana" to "Thaa", "Devanagari" to "Deva", "Bengali" to "Beng",
        "Gurmukhi" to "Guru", "Gujarati" to "Gujr", "Oriya" to "Orya", "Tamil" to "Taml", "Telugu" to "Telu",
        "Kannada" to "Knda", "Malayalam" to "Mlym", "Sinhala" to "Sinh", "Thai" to "Thai", "Lao" to "Laoo",
        "Tibetan" to "Tibt", "Myanmar" to "Mymr", "Georgian" to "Geor", "Hangul" to "Hang", "Ethiopic" to "Ethi",
        "Khmer" to "Khmr", "Meetei Mayek" to "Mtei", "Kana" to "Kana", "Han" to "Hani",
    )[script] ?: return script
    val ui = context.resources.configuration.locales[0]
    val name = java.util.Locale.Builder().setScript(code).build().getDisplayScript(ui)
    return name.ifEmpty { script }.replaceFirstChar { it.titlecase(ui) }
}

// ---- about ----

@Composable
private fun LogsScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val logs by model.logs.collectAsStateWithLifecycle()
    var confirm by remember { mutableStateOf(false) }
    val about = remember { model.aboutPhone() }
    val title = stringResource(R.string.logs_share)
    LaunchedEffect(Unit) { model.loadLogs() }
    Scaffold(
        topBar = { TopAppBar(title = { Title(stringResource(R.string.logs)) }, navigationIcon = { BackButton(model) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        LazyColumn(Modifier.fillMaxSize().padding(padding)) {
            item {
                Text(stringResource(R.string.logs_summary), Modifier.padding(horizontal = 16.dp, vertical = 8.dp))
            }
            item {
                Row(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Button(onClick = {
                        scope.launch { model.shareLogs()?.let { context.startActivity(Intent.createChooser(it, title)) } }
                    }) { Text(title) }
                    OutlinedButton(enabled = !logs.isNullOrEmpty(), onClick = { confirm = true }) { Text(stringResource(R.string.logs_clear)) }
                }
            }
            item { Text(about, Modifier.padding(horizontal = 16.dp, vertical = 8.dp), style = MaterialTheme.typography.bodySmall) }
            item { HorizontalDivider() }
            if (logs?.isEmpty() == true) item { Text(stringResource(R.string.logs_empty), Modifier.padding(16.dp)) }
            items(logs.orEmpty()) {
                Text(it, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), style = MaterialTheme.typography.bodySmall)
            }
        }
    }
    if (confirm) ConfirmDialog(stringResource(R.string.logs_clear_confirm), stringResource(R.string.logs_clear_text),
        stringResource(R.string.clear), onDismiss = { confirm = false }) { model.clearLogs() }
}

@Composable
private fun AboutScreen(model: MainViewModel, snackbar: SnackbarHostState) {
    val context = LocalContext.current
    val checking by model.checking.collectAsStateWithLifecycle()
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Title(stringResource(R.string.about)) },
                navigationIcon = { BackButton(model) },
                actions = {
                    IconButton(onClick = {
                        context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package", context.packageName, null)))
                    }) {
                        Icon(Icons.Filled.Info, contentDescription = stringResource(R.string.app_info))
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).verticalScroll(rememberScrollState()).padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(stringResource(R.string.app_name), style = MaterialTheme.typography.headlineMedium,
                modifier = Modifier.semantics { heading() })
            Text(stringResource(R.string.version, BuildConfig.VERSION_NAME), style = MaterialTheme.typography.bodyLarge)
            // stays enabled while it checks, or a screen reader would lose its place
            Button(onClick = { model.checkForUpdates(asked = true) }) {
                Text(stringResource(if (checking) R.string.update_checking else R.string.update_check))
            }
            for ((name, url) in listOf(stringResource(R.string.telegram_link) to "https://t.me/smit_tv_official",
                stringResource(R.string.github_link, stringResource(R.string.app_name)) to "https://github.com/Smit-TV/TinyVocaAndroid",
                stringResource(R.string.github_link, "tiny-voca") to "https://github.com/n4ze3m/tiny-voca",
                "Voice by Sakhiya" to "https://github.com/NikitHamal/Sakhiya")) {  // in these words: the licence of its voices asks for it
                Text(
                    buildAnnotatedString {
                        withLink(LinkAnnotation.Url(url, TextLinkStyles(SpanStyle(color = MaterialTheme.colorScheme.primary,
                            textDecoration = TextDecoration.Underline)))) {
                            append(name)
                        }
                    },
                    style = MaterialTheme.typography.bodyLarge,
                )
            }
            Text(stringResource(R.string.about_text), style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
