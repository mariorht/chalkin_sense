package es.chalkin.sense.ui.settings

import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import es.chalkin.sense.BuildConfig
import es.chalkin.sense.R
import es.chalkin.sense.data.AppSettings
import es.chalkin.sense.ui.components.ChalkinCard
import es.chalkin.sense.ui.components.ConfirmDialog
import es.chalkin.sense.ui.components.DangerButton
import es.chalkin.sense.ui.components.GhostButton
import es.chalkin.sense.ui.components.SectionLabel
import es.chalkin.sense.ui.components.formatOne
import es.chalkin.sense.ui.theme.ChalkinBorder
import es.chalkin.sense.ui.theme.ChalkinInk
import es.chalkin.sense.ui.theme.ChalkinMuted
import es.chalkin.sense.ui.theme.ChalkinOrange

@Composable
fun SettingsScreen(
    viewModel: SettingsViewModel,
    modifier: Modifier = Modifier,
) {
    val settings by viewModel.settings.collectAsStateWithLifecycle()
    val context = LocalContext.current

    var showWeightDialog by rememberSaveable { mutableStateOf(false) }
    var showClearHistory by rememberSaveable { mutableStateOf(false) }
    var versionTaps by rememberSaveable { mutableStateOf(0) }
    var unlocked by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(unlocked) {
        if (unlocked) {
            Toast.makeText(
                context,
                context.getString(R.string.settings_developer_unlocked),
                Toast.LENGTH_SHORT,
            ).show()
            unlocked = false
        }
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        SettingsSection(title = stringResource(R.string.settings_sensor)) {
            SwitchRow(
                title = stringResource(R.string.settings_autoconnect),
                description = stringResource(R.string.settings_autoconnect_desc),
                checked = settings.autoConnect,
                onCheckedChange = viewModel::setAutoConnect,
            )
            HorizontalDivider(color = ChalkinBorder, modifier = Modifier.padding(vertical = 4.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(
                        text = stringResource(R.string.settings_last_device),
                        color = ChalkinInk,
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        text = settings.lastDeviceName?.takeIf { it.isNotBlank() }
                            ?: stringResource(R.string.settings_no_device),
                        color = ChalkinMuted,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                if (!settings.lastDeviceAddress.isNullOrBlank()) {
                    TextButton(onClick = viewModel::forgetDevice) {
                        Text(
                            text = stringResource(R.string.settings_forget_device),
                            color = ChalkinMuted,
                        )
                    }
                }
            }
        }

        SettingsSection(title = stringResource(R.string.settings_measure)) {
            SwitchRow(
                title = stringResource(R.string.settings_keep_screen),
                description = stringResource(R.string.settings_keep_screen_desc),
                checked = settings.keepScreenOn,
                onCheckedChange = viewModel::setKeepScreenOn,
            )
        }

        SettingsSection(title = stringResource(R.string.settings_calibration)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(
                        text = stringResource(R.string.settings_default_weight),
                        color = ChalkinInk,
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        text = "${formatOne(settings.defaultWeightKg)} kg",
                        color = ChalkinMuted,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                TextButton(onClick = { showWeightDialog = true }) {
                    Text(stringResource(R.string.action_edit), color = ChalkinOrange)
                }
            }
        }

        if (settings.developerMode) {
            SettingsSection(title = stringResource(R.string.settings_developer)) {
                SwitchRow(
                    title = stringResource(R.string.settings_demo),
                    description = stringResource(R.string.settings_demo_desc),
                    checked = settings.demoMode,
                    onCheckedChange = viewModel::setDemoMode,
                )
            }
        }

        SettingsSection(title = stringResource(R.string.settings_about)) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable {
                        if (!settings.developerMode) {
                            versionTaps += 1
                            if (versionTaps >= 7) {
                                viewModel.setDeveloperMode(true)
                                versionTaps = 0
                                unlocked = true
                            }
                        }
                    }
                    .padding(vertical = 4.dp),
            ) {
                Text(
                    text = stringResource(R.string.settings_version),
                    color = ChalkinInk,
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                Text(
                    text = BuildConfig.VERSION_NAME,
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace,
                )
            }
            if (!settings.developerMode) {
                Text(
                    text = stringResource(R.string.settings_developer_hint),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.padding(top = 2.dp, bottom = 2.dp),
                )
            }
            HorizontalDivider(color = ChalkinBorder, modifier = Modifier.padding(vertical = 4.dp))
            LinkRow(
                text = stringResource(R.string.settings_repo),
                onClick = {
                    context.startActivity(
                        Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse("https://github.com/mariorht/chalkin_sense"),
                        ),
                    )
                },
            )
            LinkRow(
                text = stringResource(R.string.settings_license),
                onClick = {
                    context.startActivity(
                        Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse("https://www.gnu.org/licenses/gpl-3.0.html"),
                        ),
                    )
                },
            )
            Text(
                text = stringResource(R.string.settings_source, BuildConfig.VERSION_NAME),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(top = 6.dp),
            )
        }

        ChalkinCard {
            Text(
                text = stringResource(R.string.settings_clear_history),
                color = ChalkinInk,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = stringResource(R.string.settings_clear_history_desc),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(top = 2.dp, bottom = 10.dp),
            )
            DangerButton(
                text = stringResource(R.string.settings_clear_history),
                onClick = { showClearHistory = true },
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }

    if (showWeightDialog) {
        WeightDialog(
            initialKg = settings.defaultWeightKg,
            onConfirm = {
                viewModel.setDefaultWeightKg(it)
                showWeightDialog = false
            },
            onDismiss = { showWeightDialog = false },
        )
    }

    if (showClearHistory) {
        ConfirmDialog(
            title = stringResource(R.string.settings_clear_history),
            text = stringResource(R.string.settings_clear_history_confirm),
            confirmText = stringResource(R.string.action_delete),
            onConfirm = {
                viewModel.clearHistory()
                showClearHistory = false
            },
            onDismiss = { showClearHistory = false },
            destructive = true,
        )
    }
}

@Composable
private fun SettingsSection(
    title: String,
    content: @Composable () -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        SectionLabel(text = title, modifier = Modifier.padding(start = 2.dp))
        ChalkinCard(contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp)) {
            content()
        }
    }
}

@Composable
private fun SwitchRow(
    title: String,
    description: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(
                text = title,
                color = ChalkinInk,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = description,
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = androidx.compose.ui.graphics.Color.White,
                checkedTrackColor = ChalkinOrange,
            ),
        )
    }
}

@Composable
private fun LinkRow(
    text: String,
    onClick: () -> Unit,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = text,
            color = ChalkinInk,
            style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.weight(1f),
        )
        Text(
            text = "↗",
            color = ChalkinOrange,
            style = MaterialTheme.typography.bodyMedium,
        )
    }
}

@Composable
private fun WeightDialog(
    initialKg: Double,
    onConfirm: (Double) -> Unit,
    onDismiss: () -> Unit,
) {
    var value by rememberSaveable { mutableStateOf(formatOne(initialKg)) }
    var invalid by rememberSaveable { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.settings_default_weight)) },
        text = {
            Column {
                OutlinedTextField(
                    value = value,
                    onValueChange = {
                        value = it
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
                        color = ChalkinOrange,
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.padding(top = 4.dp),
                    )
                }
            }
        },
        confirmButton = {
            TextButton(
                onClick = {
                    val kg = value.replace(',', '.').toDoubleOrNull()
                    if (kg == null || kg <= 0.0) {
                        invalid = true
                    } else {
                        onConfirm(kg)
                    }
                },
            ) {
                Text(stringResource(R.string.action_save), color = ChalkinOrange)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.action_cancel), color = ChalkinMuted)
            }
        },
    )
}
