package es.chalkin.sense.ui

import android.app.Activity
import android.view.WindowManager
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import es.chalkin.sense.R
import es.chalkin.sense.ble.SenseConnectionState
import es.chalkin.sense.ui.components.AppTab
import es.chalkin.sense.ui.components.ChalkinBottomBar
import es.chalkin.sense.ui.components.ChalkinTopBar
import es.chalkin.sense.ui.components.SetStatusBarIcons
import es.chalkin.sense.ui.history.HistoryScreen
import es.chalkin.sense.ui.history.HistoryViewModel
import es.chalkin.sense.ui.measure.MeasureScreen
import es.chalkin.sense.ui.measure.MeasureViewModel
import es.chalkin.sense.ui.onboarding.OnboardingScreen
import es.chalkin.sense.ui.settings.SettingsScreen
import es.chalkin.sense.ui.settings.SettingsViewModel
import es.chalkin.sense.ui.theme.ChalkinBackground
import es.chalkin.sense.ui.theme.ChalkinError
import es.chalkin.sense.ui.theme.ChalkinInk
import es.chalkin.sense.ui.theme.ChalkinMuted
import es.chalkin.sense.ui.theme.ChalkinOrange
import es.chalkin.sense.ui.theme.ChalkinSuccess
import es.chalkin.sense.ui.theme.ChalkinSurface
import es.chalkin.sense.ui.theme.ChalkinWarning

@Composable
fun ChalkinSenseApp(appViewModel: AppViewModel = viewModel()) {
    val state by appViewModel.state.collectAsStateWithLifecycle()

    when {
        state.loading -> SplashScreen()
        !state.onboardingCompleted -> OnboardingScreen(
            onComplete = appViewModel::completeOnboarding,
        )
        else -> MainScaffold()
    }
}

@Composable
private fun MainScaffold() {
    var tab by rememberSaveable { mutableStateOf(AppTab.Measure) }
    val measureViewModel: MeasureViewModel = viewModel()
    val historyViewModel: HistoryViewModel = viewModel()
    val settingsViewModel: SettingsViewModel = viewModel()

    val measureState by measureViewModel.ui.collectAsStateWithLifecycle()
    val selectedSessionId by historyViewModel.selectedId.collectAsStateWithLifecycle()
    val selectedSession by historyViewModel.selected.collectAsStateWithLifecycle()

    SetStatusBarIcons(darkIcons = false)

    val activity = LocalContext.current as? Activity
    DisposableEffect(tab, measureState.keepScreenOn) {
        val keep = tab == AppTab.Measure && measureState.keepScreenOn
        if (keep) {
            activity?.window?.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
        onDispose {
            activity?.window?.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    val status = measureStatus(measureState)
    val showDetail = tab == AppTab.History && selectedSessionId != null
    val title = when {
        showDetail -> selectedSession?.session?.name ?: stringResource(R.string.history_title)
        tab == AppTab.Measure -> stringResource(R.string.app_name)
        tab == AppTab.History -> stringResource(R.string.history_title)
        else -> stringResource(R.string.settings_title)
    }
    val subtitle = when {
        showDetail -> null
        tab == AppTab.Measure -> measureSubtitle(measureState)
        else -> null
    }

    BackHandler(enabled = showDetail) {
        historyViewModel.select(null)
    }
    BackHandler(enabled = !showDetail && tab != AppTab.Measure) {
        tab = AppTab.Measure
    }

    Scaffold(
        containerColor = ChalkinBackground,
        topBar = {
            ChalkinTopBar(
                title = title,
                subtitle = subtitle,
                statusText = if (tab == AppTab.Measure) status.first else null,
                statusColor = if (tab == AppTab.Measure) status.second else null,
                onBack = if (showDetail) {
                    { historyViewModel.select(null) }
                } else {
                    null
                },
            )
        },
        bottomBar = {
            ChalkinBottomBar(
                selected = tab,
                onSelect = { next ->
                    if (next != AppTab.History) historyViewModel.select(null)
                    tab = next
                },
            )
        },
    ) { innerPadding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
        ) {
            when {
                showDetail -> HistoryScreen(
                    viewModel = historyViewModel,
                    modifier = Modifier.fillMaxSize(),
                )

                tab == AppTab.Measure -> MeasureScreen(
                    viewModel = measureViewModel,
                    modifier = Modifier.fillMaxSize(),
                )

                tab == AppTab.History -> HistoryScreen(
                    viewModel = historyViewModel,
                    modifier = Modifier.fillMaxSize(),
                )

                else -> SettingsScreen(
                    viewModel = settingsViewModel,
                    modifier = Modifier.fillMaxSize(),
                )
            }
        }
    }
}

@Composable
private fun measureStatus(state: es.chalkin.sense.ui.measure.MeasureUiState): Pair<String, androidx.compose.ui.graphics.Color> {
    return when (val connection = state.connection) {
        is SenseConnectionState.Connected ->
            stringResource(R.string.status_connected) to ChalkinSuccess

        is SenseConnectionState.Connecting ->
            stringResource(R.string.status_connecting) to ChalkinWarning

        is SenseConnectionState.Scanning ->
            stringResource(R.string.status_scanning) to ChalkinWarning

        is SenseConnectionState.Failed ->
            stringResource(R.string.status_error) to ChalkinError

        is SenseConnectionState.Disconnected ->
            if (state.demoMode) {
                stringResource(R.string.status_demo) to ChalkinOrange
            } else {
                stringResource(R.string.status_disconnected) to ChalkinMuted
            }
    }
}

@Composable
private fun measureSubtitle(state: es.chalkin.sense.ui.measure.MeasureUiState): String {
    return when (val connection = state.connection) {
        is SenseConnectionState.Connected ->
            connection.name ?: stringResource(R.string.app_tagline)

        is SenseConnectionState.Failed -> connection.message
        else -> state.lastDeviceName ?: stringResource(R.string.app_tagline)
    }
}

@Composable
private fun SplashScreen() {
    SetStatusBarIcons(darkIcons = true)
    Surface(color = ChalkinBackground, modifier = Modifier.fillMaxSize()) {
        Column(
            modifier = Modifier.fillMaxSize(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Image(
                painter = painterResource(R.drawable.chalkin_logo),
                contentDescription = null,
                modifier = Modifier.size(92.dp),
            )
            Text(
                text = stringResource(R.string.app_name),
                color = ChalkinInk,
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.ExtraBold,
                modifier = Modifier.padding(top = 14.dp),
            )
            Text(
                text = stringResource(R.string.app_tagline),
                color = ChalkinMuted,
                style = MaterialTheme.typography.bodyMedium,
            )
            CircularProgressIndicator(
                color = ChalkinOrange,
                modifier = Modifier.padding(top = 24.dp).size(22.dp),
                strokeWidth = 2.dp,
            )
        }
    }
}
