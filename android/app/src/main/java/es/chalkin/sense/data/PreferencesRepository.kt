package es.chalkin.sense.data

import android.content.Context
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.doublePreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.emptyPreferences
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import es.chalkin.sense.BuildConfig
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.map
import java.io.IOException

private val Context.dataStore by preferencesDataStore(name = "chalkin_sense_settings")

data class AppSettings(
    val onboardingCompleted: Boolean = false,
    val autoConnect: Boolean = true,
    val keepScreenOn: Boolean = true,
    val developerMode: Boolean = BuildConfig.DEBUG,
    val demoMode: Boolean = BuildConfig.DEBUG,
    val defaultWeightKg: Double = 10.0,
    val lastDeviceAddress: String? = null,
    val lastDeviceName: String? = null,
)

class PreferencesRepository(private val context: Context) {
    private object Keys {
        val onboardingCompleted = booleanPreferencesKey("onboarding_completed")
        val autoConnect = booleanPreferencesKey("auto_connect")
        val keepScreenOn = booleanPreferencesKey("keep_screen_on")
        val developerMode = booleanPreferencesKey("developer_mode")
        val demoMode = booleanPreferencesKey("demo_mode")
        val defaultWeightKg = doublePreferencesKey("default_weight_kg")
        val lastDeviceAddress = stringPreferencesKey("last_device_address")
        val lastDeviceName = stringPreferencesKey("last_device_name")
    }

    val settings: Flow<AppSettings> = context.dataStore.data
        .catch { error ->
            if (error is IOException) emit(emptyPreferences()) else throw error
        }
        .map { prefs ->
            AppSettings(
                onboardingCompleted = prefs[Keys.onboardingCompleted] ?: false,
                autoConnect = prefs[Keys.autoConnect] ?: true,
                keepScreenOn = prefs[Keys.keepScreenOn] ?: true,
                developerMode = prefs[Keys.developerMode] ?: BuildConfig.DEBUG,
                demoMode = prefs[Keys.demoMode] ?: BuildConfig.DEBUG,
                defaultWeightKg = prefs[Keys.defaultWeightKg] ?: 10.0,
                lastDeviceAddress = prefs[Keys.lastDeviceAddress],
                lastDeviceName = prefs[Keys.lastDeviceName],
            )
        }

    suspend fun setOnboardingCompleted(completed: Boolean) {
        context.dataStore.edit { it[Keys.onboardingCompleted] = completed }
    }

    suspend fun setAutoConnect(enabled: Boolean) {
        context.dataStore.edit { it[Keys.autoConnect] = enabled }
    }

    suspend fun setKeepScreenOn(enabled: Boolean) {
        context.dataStore.edit { it[Keys.keepScreenOn] = enabled }
    }

    suspend fun setDeveloperMode(enabled: Boolean) {
        context.dataStore.edit { it[Keys.developerMode] = enabled }
    }

    suspend fun setDemoMode(enabled: Boolean) {
        context.dataStore.edit { it[Keys.demoMode] = enabled }
    }

    suspend fun setDefaultWeightKg(kg: Double) {
        context.dataStore.edit { it[Keys.defaultWeightKg] = kg }
    }

    suspend fun setLastDevice(address: String?, name: String?) {
        context.dataStore.edit { prefs ->
            if (address == null) {
                prefs.remove(Keys.lastDeviceAddress)
                prefs.remove(Keys.lastDeviceName)
            } else {
                prefs[Keys.lastDeviceAddress] = address
                prefs[Keys.lastDeviceName] = name ?: ""
            }
        }
    }
}
