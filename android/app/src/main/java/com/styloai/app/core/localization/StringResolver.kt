package com.styloai.app.core.localization

import android.content.Context
import androidx.annotation.PluralsRes
import androidx.annotation.StringRes
import com.styloai.app.R
import dagger.hilt.android.qualifiers.ApplicationContext
import java.io.File
import java.lang.reflect.Modifier
import java.util.Locale
import javax.inject.Inject
import javax.inject.Singleton
import javax.xml.parsers.DocumentBuilderFactory
import org.w3c.dom.Element

/**
 * Abstracts localized Android string and plural lookup so ViewModels and domain mappers
 * contain zero hardcoded user-facing strings while remaining testable in pure-JVM unit tests.
 */
interface StringResolver {
    fun get(@StringRes resId: Int, vararg args: Any): String
    fun getQuantity(@PluralsRes resId: Int, quantity: Int, vararg args: Any): String
}

@Singleton
class AndroidStringResolver @Inject constructor(
    @ApplicationContext private val context: Context,
) : StringResolver {
    override fun get(@StringRes resId: Int, vararg args: Any): String =
        if (args.isEmpty()) context.getString(resId) else context.getString(resId, *args)

    override fun getQuantity(@PluralsRes resId: Int, quantity: Int, vararg args: Any): String =
        if (args.isEmpty()) {
            context.resources.getQuantityString(resId, quantity)
        } else {
            context.resources.getQuantityString(resId, quantity, *args)
        }
}

/**
 * Pure-JVM fallback resolver used by unit-test secondary constructors when Android [Context]
 * is absent; parses `res/values/strings.xml` directly and maps `R.string` / `R.plurals` IDs.
 */
object JvmStringsXmlResolver : StringResolver {
    private val trLocale: Locale = Locale.forLanguageTag("tr-TR")

    private val stringIdToName: Map<Int, String> by lazy {
        extractResourceIdMap(R.string::class.java)
    }

    private val pluralsIdToName: Map<Int, String> by lazy {
        extractResourceIdMap(R.plurals::class.java)
    }

    private data class ParsedResources(
        val strings: Map<String, String>,
        val plurals: Map<String, Map<String, String>>,
    )

    private val parsed: ParsedResources by lazy { loadStringsXml() }

    override fun get(@StringRes resId: Int, vararg args: Any): String {
        val name = stringIdToName[resId] ?: return "res_$resId"
        val template = parsed.strings[name] ?: return name
        return if (args.isEmpty()) {
            template.replace("%%", "%")
        } else {
            String.format(trLocale, template, *args)
        }
    }

    override fun getQuantity(@PluralsRes resId: Int, quantity: Int, vararg args: Any): String {
        val name = pluralsIdToName[resId] ?: return "plural_$resId"
        val quantityKey = if (quantity == 1) "one" else "other"
        val bucket = parsed.plurals[name].orEmpty()
        val template = bucket[quantityKey] ?: bucket["other"] ?: return name
        return if (args.isEmpty()) {
            template.replace("%%", "%")
        } else {
            String.format(trLocale, template, *args)
        }
    }

    private fun extractResourceIdMap(clazz: Class<*>): Map<Int, String> =
        clazz.declaredFields
            .filter { Modifier.isStatic(it.modifiers) && it.type == Int::class.javaPrimitiveType }
            .associate { field ->
                field.isAccessible = true
                field.getInt(null) to field.name
            }

    private fun loadStringsXml(): ParsedResources {
        val candidates = listOf(
            File("src/main/res/values/strings.xml"),
            File("app/src/main/res/values/strings.xml"),
            File("android/app/src/main/res/values/strings.xml"),
        )
        val xmlFile = candidates.firstOrNull { it.isFile }
            ?: return ParsedResources(emptyMap(), emptyMap())

        val doc = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(xmlFile)
        val strings = mutableMapOf<String, String>()
        val stringNodes = doc.getElementsByTagName("string")
        for (i in 0 until stringNodes.length) {
            val el = stringNodes.item(i) as? Element ?: continue
            val key = el.getAttribute("name")
            if (key.isNotBlank()) {
                strings[key] = unescapeAndroidXml(el.textContent.orEmpty())
            }
        }

        val plurals = mutableMapOf<String, Map<String, String>>()
        val pluralNodes = doc.getElementsByTagName("plurals")
        for (i in 0 until pluralNodes.length) {
            val el = pluralNodes.item(i) as? Element ?: continue
            val key = el.getAttribute("name")
            if (key.isBlank()) continue
            val items = mutableMapOf<String, String>()
            val itemNodes = el.getElementsByTagName("item")
            for (j in 0 until itemNodes.length) {
                val itemEl = itemNodes.item(j) as? Element ?: continue
                val q = itemEl.getAttribute("quantity")
                if (q.isNotBlank()) {
                    items[q] = unescapeAndroidXml(itemEl.textContent.orEmpty())
                }
            }
            plurals[key] = items
        }

        return ParsedResources(strings = strings, plurals = plurals)
    }

    private fun unescapeAndroidXml(raw: String): String =
        raw.replace("\\'", "'")
            .replace("\\\"", "\"")
            .replace("\\n", "\n")
}
