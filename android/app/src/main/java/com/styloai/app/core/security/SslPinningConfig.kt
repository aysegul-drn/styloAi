package com.styloai.app.core.security

import java.time.LocalDate
import okhttp3.CertificatePinner

data class SslPinningConfig(
    val host: String,
    val activePinSha256: String,
    val backupPinSha256: String,
    val expirationDate: LocalDate,
    val isDebugBuild: Boolean,
) {
    init {
        require(host.isNotBlank()) { "SSL pin host cannot be blank." }
        require(activePinSha256.startsWith("sha256/")) { "Active pin must use sha256/ prefix." }
        require(backupPinSha256.startsWith("sha256/")) { "Backup pin must use sha256/ prefix." }
        require(activePinSha256 != backupPinSha256) {
            "At least 2 distinct pins (active + backup) must be configured."
        }
    }

    fun buildCertificatePinner(today: LocalDate = LocalDate.now()): CertificatePinner? {
        if (isDebugBuild) {
            return null
        }
        if (!today.isBefore(expirationDate)) {
            // Expiration plan: gracefully fall back to platform CA trust after pin expiry date
            // so clients not yet updated do not suffer hard outage during certificate rotation.
            return null
        }
        return CertificatePinner.Builder()
            .add(host, activePinSha256, backupPinSha256)
            .build()
    }
}
