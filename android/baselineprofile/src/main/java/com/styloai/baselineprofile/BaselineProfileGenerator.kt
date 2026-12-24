package com.styloai.baselineprofile

import androidx.benchmark.macro.CompilationMode
import androidx.benchmark.macro.StartupMode
import androidx.benchmark.macro.StartupTimingMetric
import androidx.benchmark.macro.junit4.BaselineProfileRule
import androidx.benchmark.macro.junit4.MacrobenchmarkRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.LargeTest
import androidx.test.uiautomator.By
import androidx.test.uiautomator.Direction
import androidx.test.uiautomator.Until
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Generates ART Baseline Profiles and measures cold-start timing for:
 * 1) Cold app launch (`core-splashscreen` -> first Compose frame)
 * 2) Digital Wardrobe vertical list scrolling
 * 3) Magic Mirror Before/After comparison slider horizontal drag (F12-6).
 */
@RunWith(AndroidJUnit4::class)
@LargeTest
class BaselineProfileGenerator {

    @get:Rule
    val baselineProfileRule = BaselineProfileRule()

    @get:Rule
    val benchmarkRule = MacrobenchmarkRule()

    @Test
    fun generateCriticalJourneysBaselineProfile() {
        baselineProfileRule.collect(
            packageName = TARGET_PACKAGE,
            includeInStartupProfile = true,
        ) {
            pressHome()
            startActivityAndWait()

            // Navigate & exercise Digital Wardrobe scroll if authenticated home is visible
            val wardrobeBtn = device.findObject(By.textContains("Dijital Gardırobum"))
            if (wardrobeBtn != null) {
                wardrobeBtn.click()
                device.waitForIdle()
                val scrollable = device.findObject(By.scrollable(true))
                scrollable?.fling(Direction.DOWN)
                scrollable?.fling(Direction.UP)
                device.pressBack()
                device.waitForIdle()
            }

            // Exercise Before/After comparison slider drag when present
            val slider = device.wait(
                Until.findObject(By.descContains("Önce ve Sonra")),
                1_000L,
            )
            if (slider != null) {
                slider.drag(android.graphics.Point(slider.visibleBounds.right - 16, slider.visibleCenter.y))
                slider.drag(android.graphics.Point(slider.visibleBounds.left + 16, slider.visibleCenter.y))
            }
        }
    }

    @Test
    fun measureColdStartup() {
        benchmarkRule.measureRepeated(
            packageName = TARGET_PACKAGE,
            metrics = listOf(StartupTimingMetric()),
            compilationMode = CompilationMode.Partial(),
            iterations = 5,
            startupMode = StartupMode.COLD,
            setupBlock = { pressHome() },
        ) {
            startActivityAndWait()
        }
    }

    companion object {
        private const val TARGET_PACKAGE = "com.styloai.app"
    }
}
