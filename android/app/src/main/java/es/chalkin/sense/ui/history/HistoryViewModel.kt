package es.chalkin.sense.ui.history

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import es.chalkin.sense.ChalkinSenseApplication
import es.chalkin.sense.data.PullEntity
import es.chalkin.sense.data.SessionEntity
import es.chalkin.sense.data.SessionWithPulls
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

@OptIn(ExperimentalCoroutinesApi::class)
class HistoryViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = (application as ChalkinSenseApplication).sessions

    val sessions: StateFlow<List<SessionWithPulls>> = repository.sessions.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = emptyList(),
    )

    private val _selectedId = MutableStateFlow<Long?>(null)
    val selectedId: StateFlow<Long?> = _selectedId.asStateFlow()

    val selected: StateFlow<SessionWithPulls?> = _selectedId
        .flatMapLatest { id ->
            if (id == null) flowOf(null) else repository.session(id)
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = null,
        )

    fun select(id: Long?) {
        _selectedId.value = id
    }

    fun rename(session: SessionEntity, name: String) {
        val clean = name.trim()
        if (clean.isEmpty()) return
        viewModelScope.launch {
            repository.renameSession(session.id, clean)
        }
    }

    fun delete(session: SessionEntity) {
        viewModelScope.launch {
            repository.deleteSession(session)
            if (_selectedId.value == session.id) _selectedId.value = null
        }
    }

    fun updatePull(pull: PullEntity, label: String?, notes: String?) {
        viewModelScope.launch {
            repository.updatePull(
                pull.id,
                label?.trim()?.takeIf { it.isNotEmpty() },
                notes?.trim()?.takeIf { it.isNotEmpty() },
            )
        }
    }

    fun deletePull(pull: PullEntity) {
        viewModelScope.launch {
            repository.deletePull(pull)
        }
    }
}
