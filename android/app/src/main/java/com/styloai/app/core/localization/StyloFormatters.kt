package com.styloai.app.core.localization

import com.styloai.app.R
import com.styloai.app.feature.profile.domain.LengthUnit
import java.time.Instant
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.round

enum class WeightUnit(val wireCode: String) {
    KG("kg"),
    LB("lb"),
    ;

    fun label(strings: StringResolver): String = when (this) {
        KG -> strings.get(R.string.unit_kg)
        LB -> strings.get(R.string.unit_lb)
    }
}

/**
 * Standardized Turkish measurement unit (`cm/inç`, `kg/lb`) and date formatters (F12-4).
 */
object StyloFormatters {
    const val CM_PER_INCH = 2.54
    const val LB_PER_KG = 2.20462262

    val TR_LOCALE: Locale = Locale.forLanguageTag("tr-TR")

    private val shortDateFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("d MMM uuuu", TR_LOCALE)

    private val dateTimeFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("d MMM uuuu, HH:mm", TR_LOCALE)

    fun formatLength(
        valueCm: Double,
        unit: LengthUnit,
        strings: StringResolver,
    ): String {
        val converted = if (unit == LengthUnit.INCH) valueCm / CM_PER_INCH else valueCm
        val unitLabel = when (unit) {
            LengthUnit.CM -> strings.get(R.string.unit_cm)
            LengthUnit.INCH -> strings.get(R.string.unit_inch)
        }
        return "${formatDecimalTr(converted)} $unitLabel"
    }

    fun formatWeight(
        weightKg: Double,
        unit: WeightUnit,
        strings: StringResolver,
    ): String {
        val converted = if (unit == WeightUnit.LB) weightKg * LB_PER_KG else weightKg
        return "${formatDecimalTr(converted)} ${unit.label(strings)}"
    }

    fun formatSignedDeltaCm(
        deltaCm: Double,
        unit: LengthUnit = LengthUnit.CM,
        strings: StringResolver = JvmStringsXmlResolver,
    ): String {
        val converted = if (unit == LengthUnit.INCH) deltaCm / CM_PER_INCH else deltaCm
        val sign = if (converted >= 0.0) "+" else ""
        val unitLabel = when (unit) {
            LengthUnit.CM -> strings.get(R.string.unit_cm)
            LengthUnit.INCH -> strings.get(R.string.unit_inch)
        }
        return "$sign${String.format(TR_LOCALE, "%.1f", converted)} $unitLabel"
    }

    fun formatDecimalTr(value: Double): String {
        val rounded = round(value * 10.0) / 10.0
        return if (rounded % 1.0 == 0.0) {
            rounded.toInt().toString()
        } else {
            String.format(TR_LOCALE, "%.1f", rounded)
        }
    }

    fun formatIsoDateTr(
        isoTimestamp: String?,
        zoneId: ZoneId = ZoneId.systemDefault(),
        includeTime: Boolean = false,
    ): String {
        if (isoTimestamp.isNullOrBlank()) return ""
        val instant = runCatching { Instant.parse(isoTimestamp) }
            .recoverCatching { OffsetDateTime.parse(isoTimestamp).toInstant() }
            .getOrNull() ?: return isoTimestamp.take(10)
        val zoned = instant.atZone(zoneId)
        return if (includeTime) dateTimeFormatter.format(zoned) else shortDateFormatter.format(zoned)
    }
}
