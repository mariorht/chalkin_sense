package es.chalkin.sense.ui.settings

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import es.chalkin.sense.ChalkinSenseApplication
import es.chalkin.sense.data.AppSettings
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class SettingsViewModel(application: Application) : AndroidViewModel(application) {
    private val app = application as ChalkinSenseApplication

    val settings: StateFlow<AppSettings> = app.preferences.settings.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = AppSettings(),
    )

    fun setAutoConnect(enabled: Boolean) {
        viewModelScope.launch { app.preferences.setAutoConnect(enabled) }
    }

    fun setKeepScreenOn(enabled: Boolean) {
        viewModelScope.launch { app.preferences.setKeepScreenOn(enabled) }
    }

    fun setDefaultWeightKg(kg: Double) {
        if (kg <= 0.0) return
        viewModelScope.launch { app.preferences.setDefaultWeightKg(kg) }
    }

    fun setDeveloperMode(enabled: Boolean) {
        viewModelScope.launch { app.preferences.setDeveloperMode(enabled) }
    }

    fun setDemoMode(enabled: Boolean) {
        viewModelScope.launch { app.preferences.setDemoMode(enabled) }
    }

    fun forgetDevice() {
        viewModelScope.launch { app.preferences.setLastDevice(null, null) }
    }

    fun clearHistory() {
        viewModelScope.launch { app.sessions.clearHistory() }
    }
}
