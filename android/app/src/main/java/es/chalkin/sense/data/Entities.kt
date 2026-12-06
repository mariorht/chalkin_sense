package es.chalkin.sense.data

import androidx.room.Embedded
import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.PrimaryKey
import androidx.room.Relation

@Entity(tableName = "sessions")
data class SessionEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val name: String,
    val startedAt: Long,
    val endedAt: Long? = null,
    val deviceName: String? = null,
    val calibrationZero: Double? = null,
    val calibrationScale: Double? = null,
)

@Entity(
    tableName = "pulls",
    foreignKeys = [
        ForeignKey(
            entity = SessionEntity::class,
            parentColumns = ["id"],
            childColumns = ["sessionId"],
            onDelete = ForeignKey.CASCADE,
        ),
    ],
    indices = [Index("sessionId")],
)
data class PullEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val sessionId: Long,
    val measuredAt: Long,
    val peakKg: Double,
    val meanKg: Double,
    val rfdKgS: Double,
    val tutS: Double,
    val durationS: Double,
    val label: String? = null,
    val notes: String? = null,
)

data class SessionWithPulls(
    @Embedded val session: SessionEntity,
    @Relation(parentColumn = "id", entityColumn = "sessionId")
    val pulls: List<PullEntity>,
)
