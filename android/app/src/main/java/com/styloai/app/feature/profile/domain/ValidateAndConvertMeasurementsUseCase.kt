package com.styloai.app.feature.profile.domain

import com.styloai.app.feature.profile.data.BodyProfileUpsertRequestDto
import java.util.Locale
import javax.inject.Inject
import kotlin.math.round

enum class LengthUnit(val wireCode: String, val displayTr: String) {
    CM("cm", "cm"),
    INCH("in", "inç"),
    ;

    companion object {
        fun fromWire(code: String): LengthUnit =
            entries.firstOrNull { it.wireCode == code } ?: CM
    }
}

enum class MeasurementGuidePoint(val labelTr: String) {
    HEIGHT("Boy"),
    SHOULDER("Omuz Genişliği"),
    CHEST("Göğüs Çevresi"),
    WAIST("Bel Çevresi"),
    HIP("Kalça Çevresi"),
    INSEAM("İç Bacak Boyu"),
}

data class MeasurementFormInputs(
    val unit: LengthUnit = LengthUnit.CM,
    val heightInput: String = "",
    val weightKgInput: String = "",
    val chestInput: String = "",
    val waistInput: String = "",
    val hipInput: String = "",
    val shoulderInput: String = "",
    val inseamInput: String = "",
)

sealed interface StepValidationResult {
    data object Valid : StepValidationResult
    data class Invalid(val fieldErrors: Map<String, String>) : StepValidationResult
}

sealed interface FullProfileValidationResult {
    data class Valid(val payload: BodyProfileUpsertRequestDto) : FullProfileValidationResult
    data class Invalid(val fieldErrors: Map<String, String>) : FullProfileValidationResult
}

class ValidateAndConvertMeasurementsUseCase @Inject constructor() {

    fun convertFormUnit(form: MeasurementFormInputs, targetUnit: LengthUnit): MeasurementFormInputs {
        if (form.unit == targetUnit) return form
        fun convertLengthText(raw: String): String {
            val parsed = parseNumber(raw) ?: return raw
            val cm = if (form.unit == LengthUnit.INCH) parsed * CM_PER_INCH else parsed
            val converted = if (targetUnit == LengthUnit.INCH) cm / CM_PER_INCH else cm
            return formatOneDecimal(converted)
        }
        return form.copy(
            unit = targetUnit,
            heightInput = convertLengthText(form.heightInput),
            chestInput = convertLengthText(form.chestInput),
            waistInput = convertLengthText(form.waistInput),
            hipInput = convertLengthText(form.hipInput),
            shoulderInput = convertLengthText(form.shoulderInput),
            inseamInput = convertLengthText(form.inseamInput),
        )
    }

    fun fromCanonicalCm(
        unit: LengthUnit,
        valueCm: Double?,
    ): String {
        if (valueCm == null) return ""
        val value = if (unit == LengthUnit.INCH) valueCm / CM_PER_INCH else valueCm
        return formatOneDecimal(value)
    }

    fun validateStep(stepIndex: Int, form: MeasurementFormInputs): StepValidationResult {
        val errors = mutableMapOf<String, String>()
        when (stepIndex) {
            0 -> {
                validateRequiredLength(
                    raw = form.heightInput,
                    unit = form.unit,
                    minCm = HEIGHT_CM_MIN,
                    maxCm = HEIGHT_CM_MAX,
                    fieldKey = "height",
                    labelTr = "Boy",
                    errors = errors,
                )
                validateWeightKg(form.weightKgInput, errors)
            }
            1 -> {
                validateRequiredLength(
                    raw = form.chestInput,
                    unit = form.unit,
                    minCm = CHEST_CM_MIN,
                    maxCm = CHEST_CM_MAX,
                    fieldKey = "chest",
                    labelTr = "Göğüs çevresi",
                    errors = errors,
                )
                validateRequiredLength(
                    raw = form.waistInput,
                    unit = form.unit,
                    minCm = WAIST_CM_MIN,
                    maxCm = WAIST_CM_MAX,
                    fieldKey = "waist",
                    labelTr = "Bel çevresi",
                    errors = errors,
                )
                validateOptionalLength(
                    raw = form.shoulderInput,
                    unit = form.unit,
                    minCm = SHOULDER_CM_MIN,
                    maxCm = SHOULDER_CM_MAX,
                    fieldKey = "shoulder",
                    labelTr = "Omuz genişliği",
                    errors = errors,
                )
            }
            2 -> {
                validateRequiredLength(
                    raw = form.hipInput,
                    unit = form.unit,
                    minCm = HIP_CM_MIN,
                    maxCm = HIP_CM_MAX,
                    fieldKey = "hip",
                    labelTr = "Kalça çevresi",
                    errors = errors,
                )
                validateOptionalLength(
                    raw = form.inseamInput,
                    unit = form.unit,
                    minCm = INSEAM_CM_MIN,
                    maxCm = INSEAM_CM_MAX,
                    fieldKey = "inseam",
                    labelTr = "İç bacak boyu",
                    errors = errors,
                )
            }
        }
        return if (errors.isEmpty()) StepValidationResult.Valid else StepValidationResult.Invalid(errors)
    }

    fun validateAllAndBuildRequest(form: MeasurementFormInputs): FullProfileValidationResult {
        val allErrors = mutableMapOf<String, String>()
        for (step in 0..2) {
            val res = validateStep(step, form)
            if (res is StepValidationResult.Invalid) {
                allErrors.putAll(res.fieldErrors)
            }
        }
        if (allErrors.isNotEmpty()) {
            return FullProfileValidationResult.Invalid(allErrors)
        }

        val heightCm = roundOneDecimal(toCm(parseNumber(form.heightInput)!!, form.unit))
        val weightKg = roundOneDecimal(parseNumber(form.weightKgInput)!!)
        val chestCm = roundOneDecimal(toCm(parseNumber(form.chestInput)!!, form.unit))
        val waistCm = roundOneDecimal(toCm(parseNumber(form.waistInput)!!, form.unit))
        val hipCm = roundOneDecimal(toCm(parseNumber(form.hipInput)!!, form.unit))
        val shoulderCm = parseNumber(form.shoulderInput)?.let {
            roundOneDecimal(toCm(it, form.unit))
        }
        val inseamCm = parseNumber(form.inseamInput)?.let {
            roundOneDecimal(toCm(it, form.unit))
        }

        return FullProfileValidationResult.Valid(
            BodyProfileUpsertRequestDto(
                heightCm = heightCm,
                weightKg = weightKg,
                chestCm = chestCm,
                waistCm = waistCm,
                hipCm = hipCm,
                shoulderCm = shoulderCm,
                inseamCm = inseamCm,
                units = form.unit.wireCode,
            ),
        )
    }

    private fun validateRequiredLength(
        raw: String,
        unit: LengthUnit,
        minCm: Double,
        maxCm: Double,
        fieldKey: String,
        labelTr: String,
        errors: MutableMap<String, String>,
    ) {
        val num = parseNumber(raw)
        if (num == null) {
            errors[fieldKey] = "$labelTr zorunludur."
            return
        }
        val cm = toCm(num, unit)
        if (cm < minCm || cm > maxCm) {
            errors[fieldKey] = rangeMessageTr(labelTr, minCm, maxCm, unit)
        }
    }

    private fun validateOptionalLength(
        raw: String,
        unit: LengthUnit,
        minCm: Double,
        maxCm: Double,
        fieldKey: String,
        labelTr: String,
        errors: MutableMap<String, String>,
    ) {
        if (raw.isBlank()) return
        val num = parseNumber(raw)
        if (num == null) {
            errors[fieldKey] = "$labelTr sayısal olmalıdır."
            return
        }
        val cm = toCm(num, unit)
        if (cm < minCm || cm > maxCm) {
            errors[fieldKey] = rangeMessageTr(labelTr, minCm, maxCm, unit)
        }
    }

    private fun validateWeightKg(raw: String, errors: MutableMap<String, String>) {
        val kg = parseNumber(raw)
        if (kg == null) {
            errors["weight"] = "Kilo zorunludur."
            return
        }
        if (kg < WEIGHT_KG_MIN || kg > WEIGHT_KG_MAX) {
            errors["weight"] = "Kilo ${WEIGHT_KG_MIN.toInt()} - ${WEIGHT_KG_MAX.toInt()} kg aralığında olmalıdır."
        }
    }

    private fun rangeMessageTr(
        labelTr: String,
        minCm: Double,
        maxCm: Double,
        unit: LengthUnit,
    ): String = if (unit == LengthUnit.CM) {
        "$labelTr ${minCm.toInt()} - ${maxCm.toInt()} cm aralığında olmalıdır."
    } else {
        val minIn = formatOneDecimal(minCm / CM_PER_INCH)
        val maxIn = formatOneDecimal(maxCm / CM_PER_INCH)
        "$labelTr $minIn - $maxIn inç aralığında olmalıdır."
    }

    private fun toCm(value: Double, unit: LengthUnit): Double =
        if (unit == LengthUnit.INCH) value * CM_PER_INCH else value

    private fun parseNumber(raw: String): Double? =
        raw.trim().replace(',', '.').toDoubleOrNull()

    private fun roundOneDecimal(value: Double): Double = round(value * 10.0) / 10.0

    private fun formatOneDecimal(value: Double): String {
        val rounded = roundOneDecimal(value)
        return if (rounded % 1.0 == 0.0) {
            rounded.toInt().toString()
        } else {
            String.format(Locale.US, "%.1f", rounded)
        }
    }

    companion object {
        const val CM_PER_INCH = 2.54
        const val HEIGHT_CM_MIN = 120.0
        const val HEIGHT_CM_MAX = 230.0
        const val WEIGHT_KG_MIN = 30.0
        const val WEIGHT_KG_MAX = 250.0
        const val CHEST_CM_MIN = 55.0
        const val CHEST_CM_MAX = 180.0
        const val WAIST_CM_MIN = 45.0
        const val WAIST_CM_MAX = 170.0
        const val HIP_CM_MIN = 55.0
        const val HIP_CM_MAX = 190.0
        const val SHOULDER_CM_MIN = 28.0
        const val SHOULDER_CM_MAX = 75.0
        const val INSEAM_CM_MIN = 50.0
        const val INSEAM_CM_MAX = 120.0
    }
}
