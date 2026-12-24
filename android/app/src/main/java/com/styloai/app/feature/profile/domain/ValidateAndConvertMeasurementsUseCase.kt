package com.styloai.app.feature.profile.domain

import androidx.annotation.StringRes
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.feature.profile.data.BodyProfileUpsertRequestDto
import java.util.Locale
import javax.inject.Inject
import kotlin.math.round

enum class LengthUnit(
    val wireCode: String,
    @StringRes val labelRes: Int,
) {
    CM("cm", R.string.unit_cm),
    INCH("in", R.string.unit_inch),
    ;

    companion object {
        fun fromWire(code: String): LengthUnit =
            entries.firstOrNull { it.wireCode == code } ?: CM
    }
}

enum class MeasurementGuidePoint(@StringRes val labelRes: Int) {
    HEIGHT(R.string.profile_point_height),
    SHOULDER(R.string.profile_point_shoulder),
    CHEST(R.string.profile_point_chest),
    WAIST(R.string.profile_point_waist),
    HIP(R.string.profile_point_hip),
    INSEAM(R.string.profile_point_inseam),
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

class ValidateAndConvertMeasurementsUseCase @Inject constructor(
    private val strings: StringResolver,
) {
    constructor() : this(JvmStringsXmlResolver)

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
                    labelRes = R.string.profile_point_height,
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
                    labelRes = R.string.profile_point_chest,
                    errors = errors,
                )
                validateRequiredLength(
                    raw = form.waistInput,
                    unit = form.unit,
                    minCm = WAIST_CM_MIN,
                    maxCm = WAIST_CM_MAX,
                    fieldKey = "waist",
                    labelRes = R.string.profile_point_waist,
                    errors = errors,
                )
                validateOptionalLength(
                    raw = form.shoulderInput,
                    unit = form.unit,
                    minCm = SHOULDER_CM_MIN,
                    maxCm = SHOULDER_CM_MAX,
                    fieldKey = "shoulder",
                    labelRes = R.string.profile_point_shoulder,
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
                    labelRes = R.string.profile_point_hip,
                    errors = errors,
                )
                validateOptionalLength(
                    raw = form.inseamInput,
                    unit = form.unit,
                    minCm = INSEAM_CM_MIN,
                    maxCm = INSEAM_CM_MAX,
                    fieldKey = "inseam",
                    labelRes = R.string.profile_point_inseam,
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
        @StringRes labelRes: Int,
        errors: MutableMap<String, String>,
    ) {
        val labelTr = strings.get(labelRes)
        val num = parseNumber(raw)
        if (num == null) {
            errors[fieldKey] = strings.get(R.string.profile_err_field_required, labelTr)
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
        @StringRes labelRes: Int,
        errors: MutableMap<String, String>,
    ) {
        if (raw.isBlank()) return
        val labelTr = strings.get(labelRes)
        val num = parseNumber(raw)
        if (num == null) {
            errors[fieldKey] = strings.get(R.string.profile_err_field_numeric, labelTr)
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
            errors["weight"] = strings.get(R.string.profile_err_weight_required)
            return
        }
        if (kg < WEIGHT_KG_MIN || kg > WEIGHT_KG_MAX) {
            errors["weight"] = strings.get(
                R.string.profile_err_weight_range,
                WEIGHT_KG_MIN.toInt(),
                WEIGHT_KG_MAX.toInt(),
            )
        }
    }

    private fun rangeMessageTr(
        labelTr: String,
        minCm: Double,
        maxCm: Double,
        unit: LengthUnit,
    ): String = if (unit == LengthUnit.CM) {
        strings.get(R.string.profile_err_range_cm, labelTr, minCm.toInt(), maxCm.toInt())
    } else {
        val minIn = formatOneDecimal(minCm / CM_PER_INCH)
        val maxIn = formatOneDecimal(maxCm / CM_PER_INCH)
        strings.get(R.string.profile_err_range_inch, labelTr, minIn, maxIn)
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
