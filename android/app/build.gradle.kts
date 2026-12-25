plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt.android)
}

android {
    namespace = "com.styloai.app"
    compileSdk = 35

    val propVersionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull()
    val propVersionName = (project.findProperty("versionName") as String?)?.takeIf { it.isNotBlank() }
    val keystorePath = System.getenv("STYLOAI_KEYSTORE_PATH")?.takeIf { it.isNotBlank() }
    val keystorePassword = System.getenv("STYLOAI_KEYSTORE_PASSWORD")
    val keyAlias = System.getenv("STYLOAI_KEY_ALIAS")
    val keyPassword = System.getenv("STYLOAI_KEY_PASSWORD")

    defaultConfig {
        applicationId = "com.styloai.app"
        minSdk = 26
        targetSdk = 35
        versionCode = propVersionCode ?: 1
        versionName = propVersionName ?: "0.1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField(
            "String",
            "API_BASE_URL",
            "\"${System.getenv("STYLOAI_API_BASE_URL")?.takeIf { it.isNotBlank() } ?: "http://10.0.2.2:8000/"}\"",
        )
        buildConfigField(
            "String",
            "SSL_PIN_HOST",
            "\"${System.getenv("STYLOAI_SSL_PIN_HOST")?.takeIf { it.isNotBlank() } ?: "api.styloai.app"}\"",
        )
        buildConfigField(
            "String",
            "SSL_PIN_ACTIVE",
            "\"${System.getenv("STYLOAI_SSL_PIN_ACTIVE")?.takeIf { it.isNotBlank() } ?: "sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="}\"",
        )
        buildConfigField(
            "String",
            "SSL_PIN_BACKUP",
            "\"${System.getenv("STYLOAI_SSL_PIN_BACKUP")?.takeIf { it.isNotBlank() } ?: "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB="}\"",
        )
        buildConfigField(
            "String",
            "SSL_PIN_EXPIRATION_ISO",
            "\"${System.getenv("STYLOAI_SSL_PIN_EXPIRATION_ISO")?.takeIf { it.isNotBlank() } ?: "2027-06-30"}\"",
        )
        buildConfigField(
            "String",
            "CRASH_REPORTING_DSN",
            "\"${System.getenv("STYLOAI_CRASH_REPORTING_DSN").orEmpty()}\"",
        )
    }

    signingConfigs {
        if (keystorePath != null && keystorePassword != null && keyAlias != null && keyPassword != null) {
            create("release") {
                storeFile = file(keystorePath)
                storePassword = keystorePassword
                this.keyAlias = keyAlias
                this.keyPassword = keyPassword
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            signingConfigs.findByName("release")?.let { signingConfig = it }
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
        create("benchmark") {
            initWith(buildTypes.getByName("release"))
            signingConfig = signingConfigs.getByName("debug")
            matchingFallbacks += listOf("release")
            isDebuggable = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.core.splashscreen)
    implementation(libs.androidx.profileinstaller)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.security.crypto)
    implementation(libs.androidx.activity.compose)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.ui)
    implementation(libs.androidx.ui.graphics)
    implementation(libs.androidx.ui.tooling.preview)
    implementation(libs.androidx.material3)
    implementation(libs.androidx.navigation.compose)

    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.androidx.hilt.navigation.compose)

    implementation(libs.retrofit.core)
    implementation(libs.retrofit.converter.moshi)
    implementation(libs.okhttp.core)
    implementation(libs.moshi.core)
    implementation(libs.moshi.kotlin)
    ksp(libs.moshi.kotlin.codegen)

    implementation(libs.androidx.camera.core)
    implementation(libs.androidx.camera.camera2)
    implementation(libs.androidx.camera.lifecycle)
    implementation(libs.androidx.camera.view)
    implementation(libs.coil.compose)
    implementation(libs.androidx.room.runtime)
    implementation(libs.androidx.room.ktx)
    ksp(libs.androidx.room.compiler)
    implementation(libs.androidx.work.runtime.ktx)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    debugImplementation(libs.androidx.ui.tooling)
}
