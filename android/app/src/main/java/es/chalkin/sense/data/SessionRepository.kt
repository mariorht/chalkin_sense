package es.chalkin.sense.data

import kotlinx.coroutines.flow.Flow

class SessionRepository(private val dao: SessionDao) {
    val sessions: Flow<List<SessionWithPulls>> = dao.observeSessions()

    fun session(id: Long): Flow<SessionWithPulls?> = dao.observeSession(id)

    suspend fun createSession(
        name: String,
        startedAt: Long,
        deviceName: String?,
        calibrationZero: Double?,
        calibrationScale: Double?,
    ): Long = dao.insertSession(
        SessionEntity(
            name = name,
            startedAt = startedAt,
            deviceName = deviceName,
            calibrationZero = calibrationZero,
            calibrationScale = calibrationScale,
        ),
    )

    suspend fun finishSession(id: Long, endedAt: Long) {
        dao.finishSession(id, endedAt)
    }

    suspend fun addPull(sessionId: Long, pull: PullEndRecord): Long = dao.insertPull(
        PullEntity(
            sessionId = sessionId,
            measuredAt = pull.measuredAt,
            peakKg = pull.peakKg,
            meanKg = pull.meanKg,
            rfdKgS = pull.rfdKgS,
            tutS = pull.tutS,
            durationS = pull.durationS,
        ),
    )

    suspend fun renameSession(id: Long, name: String) = dao.renameSession(id, name)

    suspend fun closeOpenSessions(endedAt: Long) = dao.closeOpenSessions(endedAt)

    suspend fun updatePull(id: Long, label: String?, notes: String?) =
        dao.updatePull(id, label, notes)

    suspend fun deleteSession(session: SessionEntity) = dao.deleteSession(session)

    suspend fun deletePull(pull: PullEntity) = dao.deletePull(pull)

    suspend fun clearHistory() = dao.clearSessions()
}

data class PullEndRecord(
    val measuredAt: Long,
    val peakKg: Double,
    val meanKg: Double,
    val rfdKgS: Double,
    val tutS: Double,
    val durationS: Double,
)
