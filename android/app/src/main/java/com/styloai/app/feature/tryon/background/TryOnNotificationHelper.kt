package com.styloai.app.feature.tryon.background

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.styloai.app.MainActivity
import com.styloai.app.feature.tryon.data.TryOnStates

object TryOnNotificationHelper {
    const val CHANNEL_ID = "stylo_tryon_ready"
    const val EXTRA_TRYON_JOB_ID = "extra_tryon_job_id"
    const val EXTRA_TRYON_PRODUCT_ID = "extra_tryon_product_id"

    private const val CHANNEL_NAME = "Sanal Kabin Bildirimleri"
    private const val CHANNEL_DESCRIPTION = "Sanal giydirme sonucu hazır olduğunda bildirim gönderir."

    fun ensureChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                CHANNEL_NAME,
                NotificationManager.IMPORTANCE_HIGH,
            ).apply {
                description = CHANNEL_DESCRIPTION
            }
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(channel)
        }
    }

    fun hasNotificationPermission(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS,
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }

    fun showJobFinishedNotification(
        context: Context,
        jobId: String,
        productId: String,
        status: String,
    ) {
        if (!hasNotificationPermission(context)) return
        ensureChannel(context)

        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            putExtra(EXTRA_TRYON_JOB_ID, jobId)
            putExtra(EXTRA_TRYON_PRODUCT_ID, productId)
        }
        val pendingIntent = PendingIntent.getActivity(
            context,
            jobId.hashCode(),
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val (title, text) = when (status) {
            TryOnStates.DONE -> "Sanal kabin görünümün hazır!" to
                "Önce/Sonra karşılaştırmasını incelemek için dokunun."
            TryOnStates.FAILED -> "Sanal kabin tamamlanamadı" to
                "Günlük hakkınız otomatik olarak iade edildi."
            else -> return
        }

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_gallery)
            .setContentTitle(title)
            .setContentText(text)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        runCatching {
            NotificationManagerCompat.from(context).notify(jobId.hashCode(), notification)
        }
    }
}
