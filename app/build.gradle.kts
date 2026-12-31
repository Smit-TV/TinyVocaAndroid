plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

android {
    namespace = "org.tinyvoca.fast"
    compileSdk = 36

    defaultConfig {
        applicationId = "org.tinyvoca.fast"
        minSdk = 26
        targetSdk = 36
        versionCode = 19
        versionName = "1.8.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // -Pabi=arm64-v8a (phones) or -Pabi=x86_64 (the emulator); both by default
        ndk { abiFilters += (project.findProperty("abi") as String?)?.split(",") ?: listOf("arm64-v8a", "x86_64") }
    }

    buildTypes {
        release {
            // Leaves out the code and pictures of the libraries that the app never uses
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            // A private build: signed with the debug key so it installs without a keystore.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    // phonemizer loads eSpeak NG by its file path, so native libraries are unpacked on install.
    packaging {
        jniLibs { useLegacyPackaging = true }
    }

    androidResources {
        // Samples are Opus and dictionaries zlib blocks already; the eSpeak data is unpacked once on first use.
        noCompress += listOf("ogg", "tvd")
        // Android 13+: the app's own language can be chosen in the system settings, from the values-xx folders
        generateLocaleConfig = true
    }
}

chaquopy {
    defaultConfig {
        version = "3.14"
        // Python 3.14 on the PC builds the Python part: -PbuildPython=/path/to/python3.14 to choose another
        buildPython((project.findProperty("buildPython") as String?) ?: "python3.14")
        pip {
            install("numpy==2.6.0rc1")
        }
        // These read data files next to their modules, so they are unpacked rather than imported from the APK.
        extractPackages("dizione", "tiny_voca_ru", "tiny_vanya", "tvf", "num2words", "segments", "phonemizer", "pypinyin")
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2026.06.01")
    implementation(composeBom)
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-core")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.activity:activity-compose:1.12.4")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.10.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.10.0")
    implementation("androidx.datastore:datastore-preferences:1.3.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    // Runs the Korean and Japanese text front ends, which are JavaScript, away from the app and without network
    implementation("androidx.javascriptengine:javascriptengine:1.1.1")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.32.0")

    // Tests only: none of this is in the app
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")  // Android has its own; the one of the unit tests does nothing
    androidTestImplementation("androidx.test:runner:1.7.0")
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
}
