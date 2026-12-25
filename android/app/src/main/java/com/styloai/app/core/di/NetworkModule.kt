package com.styloai.app.core.di

import android.content.Context
import androidx.room.Room
import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import com.styloai.app.BuildConfig
import com.styloai.app.core.localization.AndroidStringResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.AuthHeaderInterceptor
import com.styloai.app.core.network.ConnectivityObserver
import com.styloai.app.core.network.NetworkConnectivityObserver
import com.styloai.app.core.network.RefreshedTokenPair
import com.styloai.app.core.network.TokenRefreshAuthenticator
import com.styloai.app.core.network.TokenRefreshPerformer
import com.styloai.app.core.security.EncryptedPrefsTokenStorage
import com.styloai.app.core.security.SslPinningConfig
import com.styloai.app.core.security.TokenStorage
import com.styloai.app.ui.theme.SharedPrefsThemePreferenceStorage
import com.styloai.app.ui.theme.ThemePreferenceStorage
import com.styloai.app.feature.auth.data.AuthApiService
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.AuthRefreshRequestDto
import com.styloai.app.feature.auth.data.AuthRepository
import com.styloai.app.feature.auth.data.RefreshApiService
import com.styloai.app.feature.fit.data.FitApiService
import com.styloai.app.feature.fit.data.FitGateway
import com.styloai.app.feature.fit.data.FitRepository
import com.styloai.app.feature.outfits.data.OutfitApiService
import com.styloai.app.feature.outfits.data.OutfitGateway
import com.styloai.app.feature.outfits.data.OutfitRepository
import com.styloai.app.feature.product.data.ProductApiService
import com.styloai.app.feature.product.data.ProductGateway
import com.styloai.app.feature.product.data.ProductRepository
import com.styloai.app.feature.profile.data.BodyProfileApiService
import com.styloai.app.feature.profile.data.BodyProfileGateway
import com.styloai.app.feature.profile.data.BodyProfileRepository
import com.styloai.app.feature.tryon.data.TryOnApiService
import com.styloai.app.feature.tryon.data.TryOnGateway
import com.styloai.app.feature.tryon.data.TryOnRepository
import com.styloai.app.feature.wardrobe.data.WardrobeApiService
import com.styloai.app.feature.wardrobe.data.WardrobeGateway
import com.styloai.app.feature.wardrobe.data.WardrobeLocalCleaner
import com.styloai.app.feature.wardrobe.data.WardrobeRepository
import com.styloai.app.feature.wardrobe.data.local.WardrobeDao
import com.styloai.app.feature.wardrobe.data.local.WardrobeDatabase
import dagger.Binds
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import java.time.LocalDate
import java.util.concurrent.TimeUnit
import javax.inject.Qualifier
import javax.inject.Singleton
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.moshi.MoshiConverterFactory

@Qualifier
@Retention(AnnotationRetention.BINARY)
annotation class RefreshClient

@Module
@InstallIn(SingletonComponent::class)
abstract class SecurityBindingsModule {
    @Binds
    @Singleton
    abstract fun bindTokenStorage(impl: EncryptedPrefsTokenStorage): TokenStorage

    @Binds
    @Singleton
    abstract fun bindAuthGateway(impl: AuthRepository): AuthGateway

    @Binds
    @Singleton
    abstract fun bindBodyProfileGateway(impl: BodyProfileRepository): BodyProfileGateway

    @Binds
    @Singleton
    abstract fun bindProductGateway(impl: ProductRepository): ProductGateway

    @Binds
    @Singleton
    abstract fun bindFitGateway(impl: FitRepository): FitGateway

    @Binds
    @Singleton
    abstract fun bindOutfitGateway(impl: OutfitRepository): OutfitGateway

    @Binds
    @Singleton
    abstract fun bindTryOnGateway(impl: TryOnRepository): TryOnGateway

    @Binds
    @Singleton
    abstract fun bindWardrobeGateway(impl: WardrobeRepository): WardrobeGateway

    @Binds
    @Singleton
    abstract fun bindWardrobeLocalCleaner(impl: WardrobeRepository): WardrobeLocalCleaner

    @Binds
    @Singleton
    abstract fun bindStringResolver(impl: AndroidStringResolver): StringResolver

    @Binds
    @Singleton
    abstract fun bindConnectivityObserver(impl: NetworkConnectivityObserver): ConnectivityObserver

    @Binds
    @Singleton
    abstract fun bindThemePreferenceStorage(impl: SharedPrefsThemePreferenceStorage): ThemePreferenceStorage
}

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {

    @Provides
    @Singleton
    fun provideMoshi(): Moshi = Moshi.Builder()
        .addLast(KotlinJsonAdapterFactory())
        .build()

    @Provides
    @Singleton
    fun provideSslPinningConfig(): SslPinningConfig = SslPinningConfig(
        host = BuildConfig.SSL_PIN_HOST,
        activePinSha256 = BuildConfig.SSL_PIN_ACTIVE,
        backupPinSha256 = BuildConfig.SSL_PIN_BACKUP,
        expirationDate = LocalDate.parse(BuildConfig.SSL_PIN_EXPIRATION_ISO),
        isDebugBuild = BuildConfig.DEBUG,
    )

    @Provides
    @Singleton
    @RefreshClient
    fun provideRefreshOkHttpClient(
        sslPinningConfig: SslPinningConfig,
    ): OkHttpClient {
        val builder = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(20, TimeUnit.SECONDS)
            .writeTimeout(20, TimeUnit.SECONDS)
        sslPinningConfig.buildCertificatePinner()?.let(builder::certificatePinner)
        return builder.build()
    }

    @Provides
    @Singleton
    fun provideRefreshApiService(
        @RefreshClient refreshOkHttpClient: OkHttpClient,
        moshi: Moshi,
    ): RefreshApiService = Retrofit.Builder()
        .baseUrl(BuildConfig.API_BASE_URL)
        .client(refreshOkHttpClient)
        .addConverterFactory(MoshiConverterFactory.create(moshi))
        .build()
        .create(RefreshApiService::class.java)

    @Provides
    @Singleton
    fun provideTokenRefreshAuthenticator(
        tokenStorage: TokenStorage,
        refreshApiService: RefreshApiService,
    ): TokenRefreshAuthenticator {
        val performer = TokenRefreshPerformer { refreshToken, deviceId ->
            val response = refreshApiService
                .refreshBlocking(AuthRefreshRequestDto(refreshToken, deviceId))
                .execute()
            val body = response.body()
            if (response.isSuccessful && body != null) {
                RefreshedTokenPair(body.accessToken, body.refreshToken)
            } else {
                null
            }
        }
        return TokenRefreshAuthenticator(tokenStorage, performer)
    }

    @Provides
    @Singleton
    fun provideOkHttpClient(
        authHeaderInterceptor: AuthHeaderInterceptor,
        tokenRefreshAuthenticator: TokenRefreshAuthenticator,
        sslPinningConfig: SslPinningConfig,
    ): OkHttpClient {
        val builder = OkHttpClient.Builder()
            .addInterceptor(authHeaderInterceptor)
            .authenticator(tokenRefreshAuthenticator)
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .writeTimeout(30, TimeUnit.SECONDS)
        sslPinningConfig.buildCertificatePinner()?.let(builder::certificatePinner)
        return builder.build()
    }

    @Provides
    @Singleton
    fun provideRetrofit(
        okHttpClient: OkHttpClient,
        moshi: Moshi,
    ): Retrofit = Retrofit.Builder()
        .baseUrl(BuildConfig.API_BASE_URL)
        .client(okHttpClient)
        .addConverterFactory(MoshiConverterFactory.create(moshi))
        .build()

    @Provides
    @Singleton
    fun provideAuthApiService(retrofit: Retrofit): AuthApiService =
        retrofit.create(AuthApiService::class.java)

    @Provides
    @Singleton
    fun provideBodyProfileApiService(retrofit: Retrofit): BodyProfileApiService =
        retrofit.create(BodyProfileApiService::class.java)

    @Provides
    @Singleton
    fun provideProductApiService(retrofit: Retrofit): ProductApiService =
        retrofit.create(ProductApiService::class.java)

    @Provides
    @Singleton
    fun provideFitApiService(retrofit: Retrofit): FitApiService =
        retrofit.create(FitApiService::class.java)

    @Provides
    @Singleton
    fun provideOutfitApiService(retrofit: Retrofit): OutfitApiService =
        retrofit.create(OutfitApiService::class.java)

    @Provides
    @Singleton
    fun provideTryOnApiService(retrofit: Retrofit): TryOnApiService =
        retrofit.create(TryOnApiService::class.java)

    @Provides
    @Singleton
    fun provideWardrobeApiService(retrofit: Retrofit): WardrobeApiService =
        retrofit.create(WardrobeApiService::class.java)

    @Provides
    @Singleton
    fun provideWardrobeDatabase(
        @ApplicationContext context: Context,
    ): WardrobeDatabase = Room.databaseBuilder(
        context,
        WardrobeDatabase::class.java,
        WardrobeDatabase.DATABASE_NAME,
    ).fallbackToDestructiveMigration().build()

    @Provides
    @Singleton
    fun provideWardrobeDao(database: WardrobeDatabase): WardrobeDao =
        database.wardrobeDao()
}
