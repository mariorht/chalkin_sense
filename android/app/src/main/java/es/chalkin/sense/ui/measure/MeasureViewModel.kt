package es.chalkin.sense.ui.measure

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import es.chalkin.sense.ChalkinSenseApplication
import es.chalkin.sense.R
import es.chalkin.sense.ble.DiscoveredSenseDevice
import es.chalkin.sense.ble.SenseBleClient
import es.chalkin.sense.ble.SenseConnectionState
import es.chalkin.sense.ble.SenseProtocol
import es.chalkin.sense.data.PullEndRecord
import es.chalkin.sense.demo.DemoSenseSource
import es.chalkin.sense.domain.ForceMetrics
import es.chalkin.sense.domain.MetricsSnapshot
import es.chalkin.sense.domain.PullEnd
import es.chalkin.sense.domain.WindowSample
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.max

data class CalibrationInfo(
    val zero: Double,
    val scale: Double,
    val raw: String,
)

data class LogEntry(
    val time: String,
    val text: String,
)

data class MeasureUiState(
    val connection: SenseConnectionState = SenseConnectionState.Disconnected,
    val currentKg: Double = 0.0,
    val totalMaxKg: Double = 0.0,
    val metrics: MetricsSnapshot = MetricsSnapshot.EMPTY,
    val lastPull: PullEnd? = null,
    val samples: List<WindowSample> = emptyList(),
    val log: List<LogEntry> = emptyList(),
    val calibration: CalibrationInfo? = null,
    val demoMode: Boolean = false,
    val developerMode: Boolean = false,
    val autoConnect: Boolean = true,
    val keepScreenOn: Boolean = true,
    val defaultWeightKg: Double = 10.0,
    val lastDeviceAddress: String? = null,
    val lastDeviceName: String? = null,
    val devices: List<DiscoveredSenseDevice> = emptyList(),
    val scanning: Boolean = false,
    val error: String? = null,
)

class MeasureViewModel(application: Application) : AndroidViewModel(application) {
    private val app = application as ChalkinSenseApplication
    private val client = SenseBleClient(application)
    private val demo = DemoSenseSource(viewModelScope)
    private val metrics = ForceMetrics()

    private val _ui = MutableStateFlow(MeasureUiState())
    val ui: StateFlow<MeasureUiState> = _ui.asStateFlow()

    private val sessionMutex = Mutex()
    private var sessionId: Long? = null
    private var pendingSessionStart: Long? = null
    private var demoActive = false
    private var settingsReady = false

    private val timeFormat = SimpleDateFormat("HH:mm:ss", Locale.getDefault())
    private val sessionDateFormat = SimpleDateFormat("d MMM, HH:mm", Locale.getDefault())
    private val calibrationRegex = Regex("""zero=(-?[\d.]+)\s+scale=(-?[\d.]+)""")

    init {
        observeSettings()
        observeConnection()
        observeFrames()
        observeCommands()
        observeErrors()
        observeScan()
    }

    // ---------------------------------------------------------------- acciones

    fun connect() {
        turnOffDemo()
        val state = _ui.value
        when (state.connection) {
            is SenseConnectionState.Connected,
            is SenseConnectionState.Connecting,
            is SenseConnectionState.Scanning,
            -> return

            else -> {
                val address = state.lastDeviceAddress
                if (address != null) {
                    connectToInternal(address, state.lastDeviceName, persist = false)
                } else {
                    startScan()
                }
            }
        }
    }

    fun connectTo(device: DiscoveredSenseDevice) {
        turnOffDemo()
        connectToInternal(device.address, device.name, persist = true)
    }

    fun startScan() {
        turnOffDemo()
        if (_ui.value.scanning) return
        addLog(getApplication<Application>().getString(R.string.log_scan_started))
        client.scanForDevices()
    }

    fun changeSensor() {
        turnOffDemo()
        client.disconnect()
        finishSession()
        client.scanForDevices()
    }

    fun disconnect() {
        client.disconnect()
        finishSession()
    }

    fun setDemoMode(enabled: Boolean) {
        viewModelScope.launch {
            app.preferences.setDemoMode(enabled)
        }
    }

    fun sendCommand(command: String) {
        if (_ui.value.connection !is SenseConnectionState.Connected) {
            _ui.update { it.copy(error = getApplication<Application>().getString(R.string.log_not_connected)) }
            return
        }
        client.sendCommand(command)
        addLog(getApplication<Application>().getString(R.string.log_command_sent, command))
    }

    fun tare() = sendCommand(SenseProtocol.CMD_TARE)

    fun calibrate(kg: Double) {
        if (!kg.isFinite() || kg <= 0.0) {
            _ui.update {
                it.copy(error = getApplication<Application>().getString(R.string.weight_invalid))
            }
            return
        }
        client.calibrate(kg)
        addLog(
            getApplication<Application>().getString(
                R.string.log_command_sent,
                "${SenseProtocol.CMD_CAL} $kg",
            ),
        )
    }

    fun getCalibration() = sendCommand(SenseProtocol.CMD_GET_CAL)

    fun requestStats() = sendCommand(SenseProtocol.CMD_STATS)

    fun reset() = sendCommand(SenseProtocol.CMD_RESET)

    fun simPull() = sendCommand(SenseProtocol.CMD_SIM_PULL)

    fun setSimAuto(enabled: Boolean) = sendCommand("${SenseProtocol.CMD_SIM_AUTO} ${if (enabled) 1 else 0}")

    fun clearError() {
        _ui.update { it.copy(error = null) }
    }

    fun hasPermissions(): Boolean = client.hasPermissions()

    fun requiredPermissions(): Array<String> = client.requiredPermissions()

    fun isBluetoothEnabled(): Boolean = client.isBluetoothEnabled()

    fun isBleSupported(): Boolean = client.isBleSupported()

    fun isLocationServiceEnabled(): Boolean = client.isLocationServiceEnabled()

    fun reportError(message: String) {
        _ui.update { it.copy(error = message) }
    }

    // ---------------------------------------------------------------- ajustes

    private fun observeSettings() {
        viewModelScope.launch {
            app.preferences.settings.collect { settings ->
                val first = !settingsReady
                settingsReady = true
                _ui.update { current ->
                    current.copy(
                        demoMode = settings.demoMode,
                        developerMode = settings.developerMode,
                        autoConnect = settings.autoConnect,
                        keepScreenOn = settings.keepScreenOn,
                        defaultWeightKg = settings.defaultWeightKg,
                        lastDeviceAddress = settings.lastDeviceAddress,
                        lastDeviceName = settings.lastDeviceName,
                    )
                }

                if (settings.demoMode && !demoActive) {
                    startDemo()
                } else if (!settings.demoMode && demoActive) {
                    stopDemo()
                }

                if (
                    first &&
                    settings.autoConnect &&
                    !settings.demoMode &&
                    settings.lastDeviceAddress != null &&
                    client.hasPermissions() &&
                    client.isBluetoothEnabled()
                ) {
                    connectToInternal(
                        address = settings.lastDeviceAddress,
                        name = settings.lastDeviceName,
                        persist = false,
                    )
                }
            }
        }
    }

    // -------------------------------------------------------------- conexión

    private fun connectToInternal(address: String, name: String?, persist: Boolean) {
        if (!client.hasPermissions()) {
            _ui.update {
                it.copy(error = getApplication<Application>().getString(R.string.permission_denied))
            }
            return
        }
        if (!client.isBluetoothEnabled()) {
            _ui.update {
                it.copy(error = getApplication<Application>().getString(R.string.ble_disabled))
            }
            return
        }
        finishSession()
        resetMeasurements()
        addLog(
            getApplication<Application>().getString(
                R.string.log_connecting,
                name ?: SenseProtocol.DEVICE_NAME,
            ),
        )
        client.connectTo(address, name)
        if (persist) {
            viewModelScope.launch {
                app.preferences.setLastDevice(address, name)
            }
        }
    }

    private fun observeConnection() {
        viewModelScope.launch {
            client.state.collect { state ->
                val previous = _ui.value.connection
                _ui.update { it.copy(connection = state) }

                when (state) {
                    is SenseConnectionState.Connected -> {
                        if (previous !is SenseConnectionState.Connected) {
                            resetMeasurements()
                            addLog(
                                getApplication<Application>().getString(
                                    R.string.log_connected,
                                    state.name ?: SenseProtocol.DEVICE_NAME,
                                    state.mtu,
                                ),
                            )
                            // Lectura informativa de la calibración actual.
                            sendCommand(SenseProtocol.CMD_GET_CAL)
                        }
                    }

                    is SenseConnectionState.Disconnected -> {
                        if (previous is SenseConnectionState.Connected) {
                            addLog(getApplication<Application>().getString(R.string.log_disconnected))
                            finishSession()
                        }
                        if (previous is SenseConnectionState.Scanning && _ui.value.devices.isEmpty()) {
                            addLog(getApplication<Application>().getString(R.string.log_scan_timeout))
                        }
                    }

                    is SenseConnectionState.Failed -> {
                        _ui.update { it.copy(error = state.message) }
                        finishSession()
                    }

                    else -> Unit
                }
            }
        }
    }

    // ----------------------------------------------------------------- datos

    private fun observeFrames() {
        viewModelScope.launch {
            client.frames.collect(::onFrame)
        }
        viewModelScope.launch {
            demo.frames.collect(::onFrame)
        }
    }

    private fun onFrame(frame: SenseProtocol.ForceFrame) {
        if (frame.gap > 0) metrics.addLostPackets(frame.gap)

        var snapshot = _ui.value.metrics
        var lastKg = _ui.value.currentKg
        var newTotal = _ui.value.totalMaxKg
        val isDemo = _ui.value.demoMode

        frame.samples.forEach { sample ->
            snapshot = metrics.addSample(sample.tsMs, sample.kg)
            lastKg = sample.kg
            newTotal = max(newTotal, sample.kg)

            if (snapshot.active && pendingSessionStart == null && !isDemo) {
                pendingSessionStart = System.currentTimeMillis()
            }
            snapshot.pullEnded?.let(::onPullEnded)
        }

        _ui.update {
            it.copy(
                currentKg = lastKg,
                totalMaxKg = newTotal,
                metrics = snapshot,
                samples = metrics.samples(),
            )
        }
    }

    private fun onPullEnded(pull: PullEnd) {
        _ui.update { it.copy(lastPull = pull) }
        addLog(
            getApplication<Application>().getString(
                R.string.log_pull,
                formatOne(pull.peakKg),
                formatOne(pull.meanKg),
                String.format(Locale.getDefault(), "%.0f", pull.rfdKgS),
                formatOne(pull.tutS),
                formatOne(pull.durationS),
            ),
        )

        if (_ui.value.demoMode) return

        val startedAt = pendingSessionStart ?: System.currentTimeMillis()
        pendingSessionStart = null
        val measuredAt = System.currentTimeMillis()
        val deviceName = (_ui.value.connection as? SenseConnectionState.Connected)?.name
            ?: _ui.value.lastDeviceName
        val calibration = _ui.value.calibration

        viewModelScope.launch {
            sessionMutex.withLock {
                val id = ensureSession(startedAt, deviceName, calibration)
                app.sessions.addPull(
                    id,
                    PullEndRecord(
                        measuredAt = measuredAt,
                        peakKg = pull.peakKg,
                        meanKg = pull.meanKg,
                        rfdKgS = pull.rfdKgS,
                        tutS = pull.tutS,
                        durationS = pull.durationS,
                    ),
                )
            }
        }
    }

    private suspend fun ensureSession(
        startedAt: Long,
        deviceName: String?,
        calibration: CalibrationInfo?,
    ): Long {
        sessionId?.let { return it }
        val id = app.sessions.createSession(
            name = getApplication<Application>().getString(
                R.string.session_default_name,
                sessionDateFormat.format(Date(startedAt)),
            ),
            startedAt = startedAt,
            deviceName = deviceName,
            calibrationZero = calibration?.zero,
            calibrationScale = calibration?.scale,
        )
        sessionId = id
        return id
    }

    private fun finishSession() {
        pendingSessionStart = null
        val id = sessionId ?: return
        sessionId = null
        viewModelScope.launch {
            sessionMutex.withLock {
                app.sessions.finishSession(id, System.currentTimeMillis())
            }
        }
    }

    // -------------------------------------------------------------- comandos

    private fun observeCommands() {
        viewModelScope.launch {
            client.commands.collect { text ->
                addLog(getApplication<Application>().getString(R.string.log_command_response, text))
                parseCalibration(text)
            }
        }
    }

    private fun observeErrors() {
        viewModelScope.launch {
            client.errors.collect { message ->
                _ui.update { it.copy(error = message) }
                addLog(getApplication<Application>().getString(R.string.log_error, message))
            }
        }
    }

    private fun observeScan() {
        viewModelScope.launch {
            client.devices.collect { devices ->
                _ui.update { it.copy(devices = devices) }
            }
        }
        viewModelScope.launch {
            client.scanning.collect { scanning ->
                _ui.update { it.copy(scanning = scanning) }
            }
        }
    }

    private fun parseCalibration(text: String) {
        val match = calibrationRegex.find(text) ?: return
        val zero = match.groupValues[1].toDoubleOrNull() ?: return
        val scale = match.groupValues[2].toDoubleOrNull() ?: return
        _ui.update {
            it.copy(calibration = CalibrationInfo(zero = zero, scale = scale, raw = text))
        }
    }

    // ------------------------------------------------------------------ demo

    private fun startDemo() {
        if (demoActive) return
        client.disconnect()
        finishSession()
        resetMeasurements()
        demo.start()
        demoActive = true
        addLog(getApplication<Application>().getString(R.string.log_demo_started))
    }

    private fun stopDemo() {
        if (!demoActive) return
        demo.stop()
        demoActive = false
        finishSession()
        resetMeasurements()
        addLog(getApplication<Application>().getString(R.string.log_demo_stopped))
    }

    private fun turnOffDemo() {
        if (!_ui.value.demoMode) return
        viewModelScope.launch {
            app.preferences.setDemoMode(false)
        }
        stopDemo()
        _ui.update { it.copy(demoMode = false) }
    }

    // --------------------------------------------------------------- interno

    private fun resetMeasurements() {
        metrics.reset()
        pendingSessionStart = null
        _ui.update {
            it.copy(
                currentKg = 0.0,
                totalMaxKg = 0.0,
                metrics = MetricsSnapshot.EMPTY,
                lastPull = null,
                samples = emptyList(),
                calibration = null,
            )
        }
    }

    private fun addLog(text: String) {
        val entry = LogEntry(timeFormat.format(Date()), text)
        _ui.update { it.copy(log = (listOf(entry) + it.log).take(150)) }
    }

    private fun formatOne(value: Double): String = String.format(Locale.getDefault(), "%.1f", value)

    override fun onCleared() {
        demo.stop()
        client.close()
        super.onCleared()
    }
}
