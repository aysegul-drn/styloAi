package com.styloai.app.core.security

import com.styloai.app.core.network.RefreshedTokenPair
import com.styloai.app.core.network.TokenRefreshAuthenticator
import java.time.LocalDate
import java.util.concurrent.Callable
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicInteger
import okhttp3.Protocol
import okhttp3.Request
import okhttp3.Response
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test

class InMemoryTokenStorage(
    private var access: String? = "expired_access_v1",
    private var refresh: String? = "valid_refresh_v1",
) : TokenStorage {
    override fun getAccessToken(): String? = synchronized(this) { access }
    override fun getRefreshToken(): String? = synchronized(this) { refresh }
    override fun getDeviceId(): String = "test_device"
    override fun saveTokens(accessToken: String, refreshToken: String) {
        synchronized(this) {
            access = accessToken
            refresh = refreshToken
        }
    }

    override fun clearTokens() {
        synchronized(this) {
            access = null
            refresh = null
        }
    }
}

class SecurityAndAuthenticatorTest {

    @Test
    fun `concurrent 401 responses queue and execute token refresh only once`() {
        val storage = InMemoryTokenStorage()
        val refreshCallCount = AtomicInteger(0)

        val authenticator = TokenRefreshAuthenticator(storage) { _, _ ->
            refreshCallCount.incrementAndGet()
            Thread.sleep(50)
            RefreshedTokenPair(
                accessToken = "fresh_access_v2",
                refreshToken = "fresh_refresh_v2",
            )
        }

        val startLatch = CountDownLatch(1)
        val pool = Executors.newFixedThreadPool(4)
        val tasks = (1..4).map { idx ->
            Callable {
                startLatch.await()
                val req = Request.Builder()
                    .url("https://api.styloai.app/api/v1/users/me?call=$idx")
                    .header("Authorization", "Bearer expired_access_v1")
                    .build()
                val res = Response.Builder()
                    .request(req)
                    .protocol(Protocol.HTTP_1_1)
                    .code(401)
                    .message("Unauthorized")
                    .build()
                authenticator.authenticate(null, res)
            }
        }

        val futures = tasks.map(pool::submit)
        startLatch.countDown()
        val retriedRequests = futures.map { it.get() }
        pool.shutdown()

        assertEquals(1, refreshCallCount.get())
        retriedRequests.forEach { retried ->
            assertNotNull(retried)
            assertEquals("Bearer fresh_access_v2", retried?.header("Authorization"))
        }
        assertEquals("fresh_access_v2", storage.getAccessToken())
        assertEquals("fresh_refresh_v2", storage.getRefreshToken())
    }

    @Test
    fun `ssl pinning disables in debug enforces two pins before expiry and expires gracefully`() {
        val activePin = "sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
        val backupPin = "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB="
        val expiry = LocalDate.of(2027, 6, 30)

        val debugConfig = SslPinningConfig(
            host = "api.styloai.app",
            activePinSha256 = activePin,
            backupPinSha256 = backupPin,
            expirationDate = expiry,
            isDebugBuild = true,
        )
        assertNull(debugConfig.buildCertificatePinner(LocalDate.of(2026, 12, 17)))

        val releaseConfig = debugConfig.copy(isDebugBuild = false)
        val activePinner = releaseConfig.buildCertificatePinner(LocalDate.of(2026, 12, 17))
        assertNotNull(activePinner)
        assertEquals(2, activePinner!!.pins.size)

        val expiredPinner = releaseConfig.buildCertificatePinner(LocalDate.of(2027, 7, 1))
        assertNull(expiredPinner)
    }
}
