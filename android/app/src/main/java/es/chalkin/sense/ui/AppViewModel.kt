package es.chalkin.sense.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import es.chalkin.sense.ChalkinSenseApplication
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

data class AppUiState(
    val loading: Boolean = true,
    val onboardingCompleted: Boolean = false,
)

class AppViewModel(application: Application) : AndroidViewModel(application) {
    private val app = application as ChalkinSenseApplication

    val state = app.preferences.settings
        .map { settings ->
            AppUiState(
                loading = false,
                onboardingCompleted = settings.onboardingCompleted,
            )
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = AppUiState(),
        )

    init {
        // Si el proceso murió con una sesión abierta, se cierra al volver.
        viewModelScope.launch {
            app.sessions.closeOpenSessions(System.currentTimeMillis())
        }
    }

    fun completeOnboarding() {
        viewModelScope.launch {
            app.preferences.setOnboardingCompleted(true)
        }
    }
}
