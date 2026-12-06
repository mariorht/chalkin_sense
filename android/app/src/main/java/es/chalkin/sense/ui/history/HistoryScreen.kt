package es.chalkin.sense.ui.history

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import es.chalkin.sense.R
import es.chalkin.sense.data.PullEntity
import es.chalkin.sense.data.SessionEntity
import es.chalkin.sense.data.SessionWithPulls
import es.chalkin.sense.ui.components.ChalkinCard
import es.chalkin.sense.ui.components.ConfirmDialog
import es.chalkin.sense.ui.components.DangerButton
import es.chalkin.sense.ui.components.EmptyState
import es.chalkin.sense.ui.components.GhostButton
import es.chalkin.sense.ui.components.LightStatusPill
import es.chalkin.sense.ui.components.MetricTile
import es.chalkin.sense.ui.components.SectionLabel
import es.chalkin.sense.ui.components.formatThree
import es.chalkin.sense.ui.components.kgSText
import es.chalkin.sense.ui.components.kgText
import es.chalkin.sense.ui.components.secondsText
import es.chalkin.sense.ui.theme.ChalkinBorder
import es.chalkin.sense.ui.theme.ChalkinInk
import es.chalkin.sense.ui.theme.ChalkinMuted
import es.chalkin.sense.ui.theme.ChalkinOrange
import es.chalkin.sense.ui.theme.ChalkinTeal
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun HistoryScreen(
    viewModel: HistoryViewModel,
    modifier: Modifier = Modifier,
) {
    val sessions by viewModel.sessions.collectAsStateWithLifecycle()
    val selectedId by viewModel.selectedId.collectAsStateWithLifecycle()
    val selected by viewModel.selected.collectAsStateWithLifecycle()

    if (selectedId == null) {
        SessionList(
            sessions = sessions,
            onSelect = { viewModel.select(it.session.id) },
            modifier = modifier,
        )
    } else {
        val current = selected
        if (current == null) {
            Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = ChalkinOrange)
            }
        } else {
            SessionDetail(
                session = current,
                onRename = { viewModel.rename(current.session, it) },
                onDelete = { viewModel.delete(current.session) },
                onUpdatePull = { pull, label, notes -> viewModel.updatePull(pull, label, notes) },
                onDeletePull = { viewModel.deletePull(it) },
                modifier = modifier,
            )
        }
    }
}

@Composable
private fun SessionList(
    sessions: List<SessionWithPulls>,
    onSelect: (SessionWithPulls) -> Unit,
    modifier: Modifier = Modifier,
) {
    if (sessions.isEmpty()) {
        EmptyState(
            title = stringResource(R.string.history_empty_title),
            text = stringResource(R.string.history_empty_text),
            icon = Icons.AutoMirrored.Filled.List,
            modifier = modifier.fillMaxSize(),
        )
        return
    }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        sessions.forEach { item ->
            SessionCard(item = item, onClick = { onSelect(item) })
        }
        Spacer(Modifier.height(8.dp))
    }
}

@Composable
private fun SessionCard(
    item: SessionWithPulls,
    onClick: () -> Unit,
) {
    val best = item.pulls.maxOfOrNull { it.peakKg } ?: 0.0
    val date = formatDate(item.session.startedAt)

    ChalkinCard(modifier = Modifier.clickable(onClick = onClick)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(
                    text = item.session.name,
                    color = ChalkinInk,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Spacer(Modifier.height(3.dp))
                Text(
                    text = date,
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
            Icon(
                imageVector = Icons.AutoMirrored.Filled.KeyboardArrowRight,
                contentDescription = stringResource(R.string.history_open_session),
                tint = ChalkinMuted,
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            LightStatusPill(
                text = stringResource(R.string.history_session_pulls, item.pulls.size),
                color = ChalkinTeal,
            )
            Text(
                text = stringResource(R.string.history_best, formatKg(best)),
                color = ChalkinOrange,
                style = MaterialTheme.typography.bodySmall,
                fontWeight = FontWeight.SemiBold,
            )
            Spacer(Modifier.weight(1f))
            if (item.session.endedAt == null) {
                Text(
                    text = stringResource(R.string.history_in_progress),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
        }
    }
}

@Composable
private fun SessionDetail(
    session: SessionWithPulls,
    onRename: (String) -> Unit,
    onDelete: () -> Unit,
    onUpdatePull: (PullEntity, String?, String?) -> Unit,
    onDeletePull: (PullEntity) -> Unit,
    modifier: Modifier = Modifier,
) {
    var showRename by rememberSaveable { mutableStateOf(false) }
    var showDelete by rememberSaveable { mutableStateOf(false) }
    var editingPull by rememberSaveable { mutableStateOf<Long?>(null) }
    var deletingPull by rememberSaveable { mutableStateOf<Long?>(null) }

    val best = session.pulls.maxOfOrNull { it.peakKg } ?: 0.0
    val pullToEdit = session.pulls.firstOrNull { it.id == editingPull }
    val pullToDelete = session.pulls.firstOrNull { it.id == deletingPull }

    Column(
        modifier = modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        ChalkinCard {
            Text(
                text = session.session.name,
                color = ChalkinInk,
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.ExtraBold,
            )
            Spacer(Modifier.height(4.dp))
            Text(
                text = formatDate(session.session.startedAt),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            Spacer(Modifier.height(2.dp))
            Text(
                text = stringResource(
                    R.string.history_session_device,
                    session.session.deviceName ?: stringResource(R.string.history_no_sensor),
                ),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            if (session.session.calibrationZero != null && session.session.calibrationScale != null) {
                Text(
                    text = stringResource(
                        R.string.measure_calibration_value,
                        formatThree(session.session.calibrationZero),
                        formatThree(session.session.calibrationScale),
                    ),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace,
                )
            }
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                MetricTile(
                    label = stringResource(R.string.history_pulls),
                    value = session.pulls.size.toString(),
                    accent = true,
                    modifier = Modifier.weight(1f),
                )
                MetricTile(
                    label = stringResource(R.string.history_best_label),
                    value = kgText(best),
                    modifier = Modifier.weight(1f),
                )
            }
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                GhostButton(
                    text = stringResource(R.string.action_rename),
                    onClick = { showRename = true },
                    modifier = Modifier.weight(1f),
                )
                DangerButton(
                    text = stringResource(R.string.history_delete_session),
                    onClick = { showDelete = true },
                    modifier = Modifier.weight(1f),
                )
            }
        }

        SectionLabel(
            text = stringResource(R.string.history_pulls).uppercase(),
            modifier = Modifier.padding(start = 2.dp, top = 4.dp),
        )

        if (session.pulls.isEmpty()) {
            Text(
                text = stringResource(R.string.history_no_pulls),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.padding(horizontal = 4.dp),
            )
        } else {
            session.pulls.sortedByDescending { it.measuredAt }.forEach { pull ->
                PullCard(
                    pull = pull,
                    onEdit = { editingPull = pull.id },
                    onDelete = { deletingPull = pull.id },
                )
            }
        }
        Spacer(Modifier.height(8.dp))
    }

    if (showRename) {
        RenameDialog(
            initialName = session.session.name,
            onConfirm = {
                onRename(it)
                showRename = false
            },
            onDismiss = { showRename = false },
        )
    }

    if (showDelete) {
        ConfirmDialog(
            title = stringResource(R.string.history_delete_session),
            text = stringResource(R.string.history_delete_session_confirm),
            confirmText = stringResource(R.string.action_delete),
            onConfirm = {
                showDelete = false
                onDelete()
            },
            onDismiss = { showDelete = false },
            destructive = true,
        )
    }

    if (pullToEdit != null) {
        EditPullDialog(
            pull = pullToEdit,
            onConfirm = { label, notes ->
                onUpdatePull(pullToEdit, label, notes)
                editingPull = null
            },
            onDismiss = { editingPull = null },
        )
    }

    if (pullToDelete != null) {
        ConfirmDialog(
            title = stringResource(R.string.history_delete_pull),
            text = stringResource(R.string.history_delete_pull_confirm),
            confirmText = stringResource(R.string.action_delete),
            onConfirm = {
                onDeletePull(pullToDelete)
                deletingPull = null
            },
            onDismiss = { deletingPull = null },
            destructive = true,
        )
    }
}

@Composable
private fun PullCard(
    pull: PullEntity,
    onEdit: () -> Unit,
    onDelete: () -> Unit,
) {
    ChalkinCard(contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(
                    text = pull.label ?: stringResource(R.string.history_pull),
                    color = if (pull.label != null) ChalkinOrange else ChalkinInk,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = formatTime(pull.measuredAt),
                    color = ChalkinMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
            TextButton(onClick = onEdit) {
                Text(stringResource(R.string.action_edit), color = ChalkinMuted)
            }
            TextButton(onClick = onDelete) {
                Text(stringResource(R.string.action_delete), color = ChalkinMuted)
            }
        }
        if (!pull.notes.isNullOrBlank()) {
            Text(
                text = pull.notes,
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(bottom = 6.dp),
            )
        }
        HorizontalDivider(color = ChalkinBorder)
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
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
            MetricTile(
                label = stringResource(R.string.measure_pull_rfd),
                value = kgSText(pull.rfdKgS),
                modifier = Modifier.weight(1f),
            )
        }
        Spacer(Modifier.height(6.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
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

@Composable
private fun RenameDialog(
    initialName: String,
    onConfirm: (String) -> Unit,
    onDismiss: () -> Unit,
) {
    var name by rememberSaveable { mutableStateOf(initialName) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.history_rename_session)) },
        text = {
            OutlinedTextField(
                value = name,
                onValueChange = { name = it },
                label = { Text(stringResource(R.string.history_session_name)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
        },
        confirmButton = {
            TextButton(
                onClick = { onConfirm(name) },
                enabled = name.isNotBlank(),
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

@Composable
private fun EditPullDialog(
    pull: PullEntity,
    onConfirm: (String?, String?) -> Unit,
    onDismiss: () -> Unit,
) {
    var label by rememberSaveable { mutableStateOf(pull.label.orEmpty()) }
    var notes by rememberSaveable { mutableStateOf(pull.notes.orEmpty()) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.history_edit_pull)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = label,
                    onValueChange = { label = it },
                    label = { Text(stringResource(R.string.history_pull_label)) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = notes,
                    onValueChange = { notes = it },
                    label = { Text(stringResource(R.string.history_pull_notes)) },
                    minLines = 2,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { onConfirm(label, notes) }) {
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

private fun formatDate(ts: Long): String =
    SimpleDateFormat("d MMM yyyy · HH:mm", Locale.getDefault()).format(Date(ts))

private fun formatTime(ts: Long): String =
    SimpleDateFormat("HH:mm:ss", Locale.getDefault()).format(Date(ts))

private fun formatKg(value: Double): String =
    String.format(Locale.getDefault(), "%.1f", value)
