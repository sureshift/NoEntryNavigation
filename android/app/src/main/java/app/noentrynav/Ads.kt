package app.noentrynav

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.AdSize
import com.google.android.gms.ads.AdView
import com.google.android.gms.ads.MobileAds
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/** One sponsored card from feed/ads.json. */
data class OwnAd(val id: String, val title: String, val text: String, val cta: String, val url: String, val image: String?)

/**
 * Ads come from two places: our own feed (feed/ads.json, no tracking) first, and Google AdMob only when the feed has nothing.
 * Ads are never shown while navigating, reporting, or while a pin sheet is open.
 */
object Ads {
    private const val FEED = "https://raw.githubusercontent.com/sureshift/NoEntryNavigation/main/feed/ads.json"
    @Volatile private var started = false

    fun init(ctx: Context) {
        if (started || BuildConfig.ADMOB_BANNER_ID.isEmpty()) return
        started = true
        try { MobileAds.initialize(ctx) {} } catch (_: Throwable) {}
    }

    private fun parse(t: String): List<OwnAd> {
        val o = JSONObject(t)
        if (!o.optBoolean("enabled", true)) return emptyList()
        val a = o.optJSONArray("ads") ?: return emptyList()
        val now = System.currentTimeMillis()
        return (0 until a.length()).mapNotNull { i ->
            val x = a.getJSONObject(i)
            val from = x.optLong("from", 0L); val to = x.optLong("to", Long.MAX_VALUE)
            if (now < from || now > to) return@mapNotNull null
            val url = x.optString("url")
            if (!url.startsWith("https://")) return@mapNotNull null
            OwnAd(x.optString("id", "ad$i"), x.optString("title"), x.optString("text"), x.optString("cta", "Open"), url,
                x.optString("image").takeIf { it.startsWith("https://") })
        }.filter { it.title.isNotBlank() }
    }

    /** Downloads the feed; falls back to the last copy on the phone when offline. */
    suspend fun load(ctx: Context): List<OwnAd> = withContext(Dispatchers.IO) {
        val cache = File(ctx.filesDir, "ads.json")
        try {
            val c = URL(FEED).openConnection() as HttpURLConnection
            c.connectTimeout = 8000; c.readTimeout = 8000
            val t = c.inputStream.bufferedReader().use { it.readText() }
            val ads = parse(t)
            cache.writeText(t)
            ads
        } catch (_: Throwable) {
            try { if (cache.exists()) parse(cache.readText()) else emptyList() } catch (_: Throwable) { emptyList() }
        }
    }

    suspend fun bitmap(url: String): Bitmap? = withContext(Dispatchers.IO) {
        try {
            val c = URL(url).openConnection() as HttpURLConnection
            c.connectTimeout = 8000; c.readTimeout = 8000
            c.inputStream.use { BitmapFactory.decodeStream(it) }
        } catch (_: Throwable) { null }
    }
}

/** The ad strip. Pass show=false whenever the driver is navigating or busy with something else. */
@Composable
fun AdStrip(show: Boolean) {
    if (!show) return
    val ctx = LocalContext.current
    var ads by remember { mutableStateOf<List<OwnAd>?>(null) }
    LaunchedEffect(Unit) { Ads.init(ctx); ads = Ads.load(ctx) }
    val list = ads ?: return
    val own = if (list.isEmpty()) null else remember(list) { list[(System.currentTimeMillis() / 60000 % list.size).toInt()] }
    if (own != null) {
        OwnAdCard(own)
    } else if (BuildConfig.ADMOB_BANNER_ID.isNotEmpty()) {
        AndroidView(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp).heightIn(min = 50.dp),
            factory = { c ->
                AdView(c).apply {
                    setAdSize(AdSize.BANNER)
                    adUnitId = BuildConfig.ADMOB_BANNER_ID
                    loadAd(AdRequest.Builder().build())
                }
            },
            onRelease = { it.destroy() }
        )
    }
}

@Composable
private fun OwnAdCard(ad: OwnAd) {
    val ctx = LocalContext.current
    var img by remember(ad.id) { mutableStateOf<Bitmap?>(null) }
    LaunchedEffect(ad.id) { ad.image?.let { img = Ads.bitmap(it) } }
    Surface(
        shape = RoundedCornerShape(16.dp), color = Color.White, shadowElevation = 6.dp,
        modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp).clickable {
            try { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(ad.url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: Throwable) {}
        }
    ) {
        Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
            img?.let {
                Image(it.asImageBitmap(), null, Modifier.size(48.dp).clip(RoundedCornerShape(10.dp)), contentScale = ContentScale.Crop)
                Spacer(Modifier.width(10.dp))
            }
            Column(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Ad", color = C.Muted, fontSize = 10.sp, fontWeight = FontWeight.Bold,
                        modifier = Modifier.clip(RoundedCornerShape(4.dp)).background(C.Chip).padding(horizontal = 5.dp, vertical = 1.dp))
                    Spacer(Modifier.width(6.dp))
                    Text(ad.title, color = C.Ink, fontSize = 14.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
                if (ad.text.isNotBlank()) Text(ad.text, color = C.Muted, fontSize = 12.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.width(8.dp))
            Text(ad.cta, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.clip(RoundedCornerShape(10.dp)).background(C.Primary).padding(horizontal = 12.dp, vertical = 8.dp))
        }
    }
}
