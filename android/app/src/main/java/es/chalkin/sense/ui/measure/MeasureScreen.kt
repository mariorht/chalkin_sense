package es.chalkin.sense.ui.measure

import android.bluetooth.BluetoothAdapter
import android.content.Intent
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import es.chalkin.sense.R
import es.chalkin.sense.ble.DiscoveredSenseDevice
import es.chalkin.sense.ble.SenseConnectionState
import es.chalkin.sense.ui.components.ChalkinCard
import es.chalkin.sense.ui.components.DangerButton
import es.chalkin.sense.ui.components.EmptyState
import es.chalkin.sense.ui.components.ForceChart
import es.chalkin.sense.ui.components.GhostButton
import es.chalkin.sense.ui.components.LightStatusPill
import es.chalkin.sense.ui.components.MetricTile
import es.chalkin.sense.ui.components.PrimaryButton
import es.chalkin.sense.ui.components.SectionLabel
import es.chalkin.sense.ui.components.formatOne
import es.chalkin.sense.ui.components.formatThree
import es.chalkin.sense.ui.components.hzText
import es.chalkin.sense.ui.components.kgSText
import es.chalkin.sense.ui.components.kgText
import es.chalkin.sense.ui.components.secondsText
import es.chalkin.sense.ui.theme.ChalkinBorder
import es.chalkin.sense.ui.theme.ChalkinError
import es.chalkin.sense.ui.theme.ChalkinInk
import es.chalkin.sense.ui.theme.ChalkinMuted
import es.chalkin.sense.ui.theme.ChalkinOrange
import es.chalkin.sense.ui.theme.ChalkinSuccess
import es.chalkin.sense.ui.theme.ChalkinSurface
import es.chalkin.sense.ui.theme.ChalkinWarning

@Composable
fun MeasureScreen(
    viewModel: MeasureViewModel,
    modifier: Modifier = Modifier,
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current

    var pendingConnect by rememberSaveable { mutableStateOf(false) }
    var pendingScan by rememberSaveable { mutableStateOf(false) }
    var showPermissionDialog by rememberSaveable { mutableStateOf(false) }
    var showLocationDialog by rememberSaveable { mutableStateOf(false) }
    var showSensorPicker by rememberSaveable { mutableStateOf(false) }
    var showWizard by rememberSaveable { mutableStateOf(false) }
    var showAdvanced by rememberSaveable { mutableStateOf(false) }
    var showResetConfirm by rememberSaveable { mutableStateOf(false) }
    var weightText by rememberSaveable { mutableStateOf("") }

    LaunchedEffect(state.defaultWeightKg) {
        if (weightText.isBlank()) weightText = formatOne(state.defaultWeightKg)
    }
    LaunchedEffect(state.scanning) {
        if (state.scanning) showSensorPicker = true
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions(),
    ) {
        if (viewModel.hasPermissions()) {
            if (pendingConnect) {
                pendingConnect = false
                viewModel.connect()
            } else if (pendingScan) {
                pendingScan = false
                viewModel.startScan()
                showSensorPicker = true
            }
        } else {
            pendingConnect = false
            pendingScan = false
            viewModel.reportError(context.getString(R.string.permission_denied))
        }
    }

    val enableBluetoothLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult(),
    ) {
        if (viewModel.isBluetoothEnabled()) {
            if (viewModel.hasPermissions()) {
                if (pendingConnect) {
                    pendingConnect = false
                    viewModel.connect()
                } else if (pendingScan) {
                    pendingScan = false
                    viewModel.startScan()
                    showSensorPicker = true
                }
            } else {
                showPermissionDialog = true
            }
        } else {
            pendingConnect = false
            pendingScan = false
            viewModel.reportError(context.getString(R.string.ble_disabled))
        }
    }

    fun startConnectFlow(scanOnly: Boolean) {
        if (!viewModel.isBleSupported()) {
            viewModel.reportError(context.getString(R.string.ble_no_ble))
            return
        }
        if (!viewModel.isBluetoothEnabled()) {
            pendingConnect = !scanOnly
            pendingScan = scanOnly
            enableBluetoothLauncher.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))
            return
        }
        if (!viewModel.hasPermissions()) {
            pendingConnect = !scanOnly
            pendingScan = scanOnly
            showPermissionDialog = true
            return
        }
        if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.R && !viewModel.isLocationServiceEnabled()) {
            showLocationDialog = true
            return
        }
        if (scanOnly) {
            viewModel.startScan()
            showSensorPicker = true
        } else {
            viewModel.connect()
        }
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (state.error != null) {
            ErrorBanner(
                message = state.error.orEmpty(),
                onDismiss = viewModel::clearError,
            )
        }

        ConnectionCard(
            state = state,
            onConnect = { startConnectFlow(scanOnly = false) },
            onDisconnect = viewModel::disconnect,
            onChangeSensor = {
                if (state.connection is SenseConnectionState.Connected) {
                    viewModel.changeSensor()
                    showSensorPicker = true
                } else {
                    startConnectFlow(scanOnly = true)
                }
            },
            onFindSensor = { startConnectFlow(scanOnly = true) },
            onStopDemo = { viewModel.setDemoMode(false) },
        )

        LiveCard(state)

        LastPullCard(state)

        CalibrationCard(
            state = state,
            weightText = weightText,
            onWeightChange = { weightText = it },
            showAdvanced = showAdvanced,
            onToggleAdvanced = { showAdvanced = !showAdvanced },
            onOpenWizard = { showWizard = true },
            onTare = viewModel::tare,
            onGetCalibration = viewModel::getCalibration,
            onCalibrate = {
                val weight = weightText.replace(',', '.').toDoubleOrNull()
                if (weight != null && weight > 0) {
                    viewModel.calibrate(weight)
                } else {
                    viewModel.reportError(context.getString(R.string.weight_invalid))
                }
            },
            onStats = viewModel::requestStats,
            onReset = { showResetConfirm = true },
            onSimPull = viewModel::simPull,
            onSimAuto = viewModel::setSimAuto,
        )

        LogCard(state)
    }

    if (showPermissionDialog) {
        AlertDialog(
            onDismissRequest = {
                showPermissionDialog = false
                pendingConnect = false
                pendingScan = false
            },
            title = { Text(stringResource(R.string.permission_title)) },
            text = { Text(stringResource(R.string.permission_text)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        showPermissionDialog = false
                        permissionLauncher.launch(viewModel.requiredPermissions())
                    },
                ) {
                    Text(stringResource(R.string.permission_allow), color = ChalkinOrange)
                }
            },
            dismissButton = {
                TextButton(
                    onClick = {
                        showPermissionDialog = false
                        pendingConnect = false
                        pendingScan = false
                    },
                ) {
                    Text(stringResource(R.string.action_cancel), color = ChalkinMuted)
                }
            },
        )
    }

    if (showLocationDialog) {
        AlertDialog(
            onDismissRequest = { showLocationDialog = false },
            title = { Text(stringResource(R.string.location_disabled_title)) },
            text = { Text(stringResource(R.string.location_disabled_text)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        showLocationDialog = false
                        context.startActivity(Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS))
                    },
                ) {
                    Text(stringResource(R.string.location_enable), color = ChalkinOrange)
                }
            },
            dismissButton = {
                TextButton(onClick = { showLocationDialog = false }) {
                    Text(stringResource(R.string.action_cancel), color = ChalkinMuted)
                }
            },
        )
    }

    if (showSensorPicker) {
        SensorPickerDialog(
            scanning = state.scanning,
            devices = state.devices,
            onSelect = { device ->
                showSensorPicker = false
                viewModel.connectTo(device)
            },
            onScanAgain = { viewModel.startScan() },
            onDismiss = { showSensorPicker = false },
        )
    }

    if (showWizard) {
        CalibrationWizardDialog(
            connected = state.connection is SenseConnectionState.Connected,
            calibration = state.calibration,
            defaultWeightKg = state.defaultWeightKg,
            onTare = viewModel::tare,
            onCalibrate = viewModel::calibrate,
            onGetCalibration = viewModel::getCalibration,
            onDismiss = { showWizard = false },
        )
    }

    if (showResetConfirm) {
        AlertDialog(
            onDismissRequest = { showResetConfirm = false },
            title = { Text(stringResource(R.string.measure_reset_confirm_title)) },
            text = { Text(stringResource(R.string.measure_reset_confirm_text)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        showResetConfirm = false
                        viewModel.reset()
                    },
                ) {
                    Text(stringResource(R.string.measure_reset), color = ChalkinError)
                }
            },
            dismissButton = {
                TextButton(onClick = { showResetConfirm = false }) {
                    Text(stringResource(R.string.action_cancel), color = ChalkinMuted)
                }
            },
        )
    }
}

@Composable
private fun ConnectionCard(
    state: MeasureUiState,
    onConnect: () -> Unit,
    onDisconnect: () -> Unit,
    onChangeSensor: () -> Unit,
    onFindSensor: () -> Unit,
    onStopDemo: () -> Unit,
) {
    val connected = state.connection is SenseConnectionState.Connected
    val busy = state.connection is SenseConnectionState.Connecting ||
        state.connection is SenseConnectionState.Scanning

    val statusText = when (val connection = state.connection) {
        is SenseConnectionState.Connected -> stringResource(R.string.status_connected)
        is SenseConnectionState.Connecting -> stringResource(R.string.status_connecting)
        is SenseConnectionState.Scanning -> stringResource(R.string.status_scanning)
        is SenseConnectionState.Failed -> stringResource(R.string.status_error)
        is SenseConnectionState.Disconnected -> if (state.demoMode) {
            stringResource(R.string.status_demo)
        } else {
            stringResource(R.string.status_disconnected)
        }
    }
    val statusColor = when {
        state.demoMode -> ChalkinOrange
        connected -> ChalkinSuccess
        busy -> ChalkinWarning
        state.connection is SenseConnectionState.Failed -> ChalkinError
        else -> ChalkinMuted
    }
    val detail = when (val connection = state.connection) {
        is SenseConnectionState.Connected -> connection.name ?: stringResource(R.string.app_name)
        is SenseConnectionState.Failed -> connection.message
        else -> if (state.demoMode) {
            stringResource(R.string.measure_demo_banner)
        } else {
            stringResource(R.string.measure_connect_hint)
        }
    }

    ChalkinCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            LightStatusPill(text = statusText, color = statusColor)
            Spacer(Modifier.weight(1f))
            if (state.demoMode) {
                TextButton(onClick = onStopDemo) {
                    Text(stringResource(R.string.measure_demo_stop), color = ChalkinOrange)
                }
            } else {
                Text(
                    text = state.lastDeviceName ?: stringResource(R.string.app_name),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        Spacer(Modifier.height(10.dp))
        Text(
            text = detail,
            color = ChalkinInk,
            style = MaterialTheme.typography.bodyMedium,
        )
        Spacer(Modifier.height(12.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (connected) {
                DangerButton(
                    text = stringResource(R.string.action_disconnect),
                    onClick = onDisconnect,
                    modifier = Modifier.weight(1f),
                )
                GhostButton(
                    text = stringResource(R.string.action_change_sensor),
                    onClick = onChangeSensor,
                    modifier = Modifier.weight(1f),
                )
            } else {
                PrimaryButton(
                    text = stringResource(R.string.action_connect),
                    onClick = onConnect,
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                )
                GhostButton(
                    text = stringResource(R.string.measure_search_sensor),
                    onClick = onFindSensor,
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }
}

@Composable
private fun LiveCard(state: MeasureUiState) {
    ChalkinCard {
        Row(verticalAlignment = Alignment.Bottom) {
            Column(Modifier.weight(1f)) {
                SectionLabel(stringResource(R.string.measure_current_force))
                Row(verticalAlignment = Alignment.Bottom) {
                    Text(
                        text = formatOne(state.currentKg),
                        color = ChalkinInk,
                        style = MaterialTheme.typography.displayLarge,
                    )
                    Text(
                        text = " kg",
                        color = ChalkinMuted,
                        style = MaterialTheme.typography.headlineMedium,
                        modifier = Modifier.padding(bottom = 7.dp),
                    )
                }
            }
            if (state.metrics.active) {
                LightStatusPill(
                    text = stringResource(R.string.measure_live),
                    color = ChalkinOrange,
                )
            }
        }
        Spacer(Modifier.height(6.dp))
        ForceChart(samples = state.samples)
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            MetricTile(
                label = stringResource(R.string.measure_total_max),
                value = if (state.totalMaxKg > 0) kgText(state.totalMaxKg) else "— kg",
                accent = true,
                modifier = Modifier.weight(1f),
            )
            MetricTile(
                label = stringResource(R.string.measure_rate),
                value = hzText(state.metrics.rateHz),
                modifier = Modifier.weight(1f),
            )
            MetricTile(
                label = stringResource(R.string.measure_lost),
                value = state.metrics.lostPackets.toString(),
                modifier = Modifier.weight(1f),
            )
        }
        val connected = state.connection is SenseConnectionState.Connected
        if (!connected && !state.demoMode) {
            Spacer(Modifier.height(8.dp))
            Text(
                text = stringResource(R.string.measure_waiting),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}

@Composable
private fun LastPullCard(state: MeasureUiState) {
    ChalkinCard {
        SectionLabel(stringResource(R.string.measure_last_pull))
        Spacer(Modifier.height(8.dp))
        val pull = state.lastPull
        if (pull == null) {
            Text(
                text = stringResource(R.string.measure_no_pull),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodyMedium,
            )
            Spacer(Modifier.height(4.dp))
            Text(
                text = stringResource(R.string.measure_pull_hint),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        } else {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                MetricTile(
                    label = stringResource(R.string.measure_pull_max),
                    value = kgText(pull.peakKg),
                    accent = true,
                    modifier = Modifier.weight(1f),
                )
                MetricTile(
                    label = stringResource(R.string.measure_pull_mean),
                    value = kgText(pull.meanKg),
                    modifier = Modifier.weight(1f),
                )
            }
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                MetricTile(
                    label = stringResource(R.string.measure_pull_rfd),
                    value = kgSText(pull.rfdKgS),
                    modifier = Modifier.weight(1f),
                )
                MetricTile(
                    label = stringResource(R.string.measure_pull_tut),
                    value = secondsText(pull.tutS),
                    modifier = Modifier.weight(1f),
                )
                MetricTile(
                    label = stringResource(R.string.measure_pull_duration),
                    value = secondsText(pull.durationS),
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }
}

@Composable
private fun CalibrationCard(
    state: MeasureUiState,
    weightText: String,
    onWeightChange: (String) -> Unit,
    showAdvanced: Boolean,
    onToggleAdvanced: () -> Unit,
    onOpenWizard: () -> Unit,
    onTare: () -> Unit,
    onGetCalibration: () -> Unit,
    onCalibrate: () -> Unit,
    onStats: () -> Unit,
    onReset: () -> Unit,
    onSimPull: () -> Unit,
    onSimAuto: (Boolean) -> Unit,
) {
    val connected = state.connection is SenseConnectionState.Connected
    var simAuto by rememberSaveable { mutableStateOf(false) }

    ChalkinCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionLabel(
                text = stringResource(R.string.measure_calibration),
                modifier = Modifier.weight(1f),
            )
            TextButton(onClick = onOpenWizard, enabled = connected) {
                Text(
                    text = stringResource(R.string.measure_calibrate),
                    color = if (connected) ChalkinOrange else ChalkinMuted,
                )
            }
        }
        val calibration = state.calibration
        if (calibration != null) {
            Text(
                text = stringResource(
                    R.string.measure_calibration_value,
                    formatThree(calibration.zero),
                    formatThree(calibration.scale),
                ),
                color = ChalkinInk,
                style = MaterialTheme.typography.bodyMedium,
                fontFamily = FontFamily.Monospace,
            )
        } else {
            Text(
                text = stringResource(R.string.measure_calibration_unknown),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodyMedium,
            )
        }
        Spacer(Modifier.height(4.dp))
        Text(
            text = stringResource(R.string.measure_calibration_hint),
            color = ChalkinMuted,
            style = MaterialTheme.typography.bodySmall,
        )
        TextButton(onClick = onToggleAdvanced) {
            Text(
                text = if (showAdvanced) "− ${stringResource(R.string.measure_advanced)}"
                else "+ ${stringResource(R.string.measure_advanced)}",
                color = ChalkinMuted,
            )
        }
        if (showAdvanced) {
            HorizontalDivider(color = ChalkinBorder)
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                GhostButton(
                    text = stringResource(R.string.measure_tare),
                    onClick = onTare,
                    enabled = connected,
                    modifier = Modifier.weight(1f),
                )
                GhostButton(
                    text = stringResource(R.string.measure_get_cal),
                    onClick = onGetCalibration,
                    enabled = connected,
                    modifier = Modifier.weight(1f),
                )
            }
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(
                value = weightText,
                onValueChange = onWeightChange,
                label = { Text(stringResource(R.string.measure_weight)) },
                singleLine = true,
                enabled = connected,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(Modifier.height(8.dp))
            PrimaryButton(
                text = stringResource(R.string.measure_calibrate_with),
                onClick = onCalibrate,
                enabled = connected,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                GhostButton(
                    text = stringResource(R.string.measure_stats),
                    onClick = onStats,
                    enabled = connected,
                    modifier = Modifier.weight(1f),
                )
                DangerButton(
                    text = stringResource(R.string.measure_reset),
                    onClick = onReset,
                    enabled = connected,
                    modifier = Modifier.weight(1f),
                )
            }
            if (state.developerMode) {
                Spacer(Modifier.height(10.dp))
                SectionLabel(stringResource(R.string.measure_simulation))
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    GhostButton(
                        text = stringResource(R.string.settings_sim_pull),
                        onClick = onSimPull,
                        enabled = connected,
                        modifier = Modifier.weight(1f),
                    )
                    GhostButton(
                        text = stringResource(R.string.settings_sim_auto) +
                            if (simAuto) " · ON" else " · OFF",
                        onClick = {
                            simAuto = !simAuto
                            onSimAuto(simAuto)
                        },
                        enabled = connected,
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun LogCard(state: MeasureUiState) {
    ChalkinCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionLabel(
                text = stringResource(R.string.measure_log),
                modifier = Modifier.weight(1f),
            )
            Text(
                text = state.log.size.toString(),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        }
        Spacer(Modifier.height(8.dp))
        if (state.log.isEmpty()) {
            Text(
                text = stringResource(R.string.measure_log_empty),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        } else {
            LazyColumn(modifier = Modifier.heightIn(max = 190.dp)) {
                items(state.log, key = { it.time + it.text }) { entry ->
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Text(
                            text = entry.time,
                            color = ChalkinMuted,
                            fontSize = 10.sp,
                            fontFamily = FontFamily.Monospace,
                        )
                        Text(
                            text = entry.text,
                            color = ChalkinInk,
                            fontSize = 11.sp,
                            lineHeight = 15.sp,
                            fontFamily = FontFamily.Monospace,
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun ErrorBanner(
    message: String,
    onDismiss: () -> Unit,
) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        color = ChalkinError.copy(alpha = 0.08f),
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(1.dp, ChalkinError.copy(alpha = 0.25f)),
    ) {
        Row(
            modifier = Modifier.padding(start = 12.dp, end = 4.dp, top = 4.dp, bottom = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(
                imageVector = Icons.Filled.Warning,
                contentDescription = null,
                tint = ChalkinError,
                modifier = Modifier.size(20.dp),
            )
            Spacer(Modifier.width(8.dp))
            Text(
                text = message,
                color = ChalkinError,
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.weight(1f),
            )
            IconButton(onClick = onDismiss) {
                Icon(
                    imageVector = Icons.Filled.Close,
                    contentDescription = null,
                    tint = ChalkinError,
                    modifier = Modifier.size(18.dp),
                )
            }
        }
    }
}

@Composable
private fun SensorPickerDialog(
    scanning: Boolean,
    devices: List<DiscoveredSenseDevice>,
    onSelect: (DiscoveredSenseDevice) -> Unit,
    onScanAgain: () -> Unit,
    onDismiss: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.sensor_picker_title)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    text = stringResource(R.string.sensor_picker_hint),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
                if (scanning) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(18.dp),
                            strokeWidth = 2.dp,
                            color = ChalkinOrange,
                        )
                        Text(
                            text = stringResource(R.string.sensor_picker_scanning),
                            color = ChalkinMuted,
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
                if (devices.isEmpty() && !scanning) {
                    Text(
                        text = stringResource(R.string.sensor_picker_empty),
                        color = ChalkinMuted,
                        style = MaterialTheme.typography.bodySmall,
                    )
                } else {
                    LazyColumn(modifier = Modifier.heightIn(max = 280.dp)) {
                        items(devices, key = { it.address }) { device ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clickable { onSelect(device) }
                                    .padding(vertical = 9.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(
                                        text = device.name,
                                        color = ChalkinInk,
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = FontWeight.SemiBold,
                                    )
                                    Text(
                                        text = device.address,
                                        color = ChalkinMuted,
                                        style = MaterialTheme.typography.bodySmall,
                                        fontFamily = FontFamily.Monospace,
                                    )
                                }
                                Text(
                                    text = "${device.rssi} dBm",
                                    color = ChalkinMuted,
                                    style = MaterialTheme.typography.bodySmall,
                                )
                            }
                            HorizontalDivider(color = ChalkinBorder)
                        }
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.action_close), color = ChalkinMuted)
            }
        },
        dismissButton = {
            if (!scanning) {
                TextButton(onClick = onScanAgain) {
                    Text(stringResource(R.string.action_scan_again), color = ChalkinOrange)
                }
            }
        },
    )
}

@Composable
private fun CalibrationWizardDialog(
    connected: Boolean,
    calibration: CalibrationInfo?,
    defaultWeightKg: Double,
    onTare: () -> Unit,
    onCalibrate: (Double) -> Unit,
    onGetCalibration: () -> Unit,
    onDismiss: () -> Unit,
) {
    var step by rememberSaveable { mutableStateOf(0) }
    var weight by rememberSaveable { mutableStateOf(defaultWeightKg.toString()) }
    var invalid by rememberSaveable { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = stringResource(R.string.calibration_wizard_title),
                    modifier = Modifier.weight(1f),
                    fontWeight = FontWeight.Bold,
                )
                Text(
                    text = "${step + 1}/3",
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                when (step) {
                    0 -> {
                        Text(
                            text = stringResource(R.string.calibration_step_zero),
                            fontWeight = FontWeight.Bold,
                        )
                        Text(
                            text = stringResource(R.string.calibration_step_zero_desc),
                            color = ChalkinMuted,
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }

                    1 -> {
                        Text(
                            text = stringResource(R.string.calibration_step_weight),
                            fontWeight = FontWeight.Bold,
                        )
                        Text(
                            text = stringResource(R.string.calibration_step_weight_desc),
                            color = ChalkinMuted,
                            style = MaterialTheme.typography.bodySmall,
                        )
                        OutlinedTextField(
                            value = weight,
                            onValueChange = {
                                weight = it
                                invalid = false
                            },
                            label = { Text(stringResource(R.string.weight_dialog_label)) },
                            singleLine = true,
                            isError = invalid,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                            modifier = Modifier.fillMaxWidth(),
                        )
                        if (invalid) {
                            Text(
                                text = stringResource(R.string.weight_invalid),
                                color = ChalkinError,
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                    }

                    else -> {
                        Text(
                            text = stringResource(R.string.calibration_step_verify),
                            fontWeight = FontWeight.Bold,
                        )
                        Text(
                            text = stringResource(R.string.calibration_step_verify_desc),
                            color = ChalkinMuted,
                            style = MaterialTheme.typography.bodySmall,
                        )
                        Text(
                            text = calibration?.let {
                                stringResource(
                                    R.string.measure_calibration_value,
                                    formatThree(it.zero),
                                    formatThree(it.scale),
                                )
                            } ?: stringResource(R.string.measure_calibration_unknown),
                            color = ChalkinInk,
                            fontFamily = FontFamily.Monospace,
                            style = MaterialTheme.typography.bodyMedium,
                        )
                        TextButton(onClick = onGetCalibration, enabled = connected) {
                            Text(
                                text = stringResource(R.string.measure_get_cal),
                                color = ChalkinOrange,
                            )
                        }
                    }
                }
            }
        },
        confirmButton = {
            when (step) {
                0 -> TextButton(
                    onClick = {
                        onTare()
                        step = 1
                    },
                    enabled = connected,
                ) {
                    Text(stringResource(R.string.measure_tare), color = ChalkinOrange)
                }

                1 -> TextButton(
                    onClick = {
                        val value = weight.replace(',', '.').toDoubleOrNull()
                        if (value == null || value <= 0.0) {
                            invalid = true
                        } else {
                            onCalibrate(value)
                            step = 2
                        }
                    },
                    enabled = connected,
                ) {
                    Text(stringResource(R.string.measure_calibrate_with), color = ChalkinOrange)
                }

                else -> TextButton(onClick = onDismiss) {
                    Text(stringResource(R.string.action_close), color = ChalkinOrange)
                }
            }
        },
        dismissButton = {
            if (step < 2) {
                TextButton(onClick = onDismiss) {
                    Text(stringResource(R.string.action_cancel), color = ChalkinMuted)
                }
            }
        },
    )
}
