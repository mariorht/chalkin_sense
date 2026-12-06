package es.chalkin.sense.data

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Delete
import androidx.room.Insert
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.Transaction
import android.content.Context
import kotlinx.coroutines.flow.Flow

@Dao
interface SessionDao {
    @Insert
    suspend fun insertSession(session: SessionEntity): Long

    @Insert
    suspend fun insertPull(pull: PullEntity): Long

    @Query("UPDATE sessions SET endedAt = :endedAt WHERE id = :id")
    suspend fun finishSession(id: Long, endedAt: Long)

    @Query("UPDATE sessions SET name = :name WHERE id = :id")
    suspend fun renameSession(id: Long, name: String)

    @Query("UPDATE sessions SET endedAt = :endedAt WHERE endedAt IS NULL")
    suspend fun closeOpenSessions(endedAt: Long)

    @Query("UPDATE pulls SET label = :label, notes = :notes WHERE id = :id")
    suspend fun updatePull(id: Long, label: String?, notes: String?)

    @Delete
    suspend fun deleteSession(session: SessionEntity)

    @Delete
    suspend fun deletePull(pull: PullEntity)

    @Transaction
    @Query("SELECT * FROM sessions ORDER BY startedAt DESC")
    fun observeSessions(): Flow<List<SessionWithPulls>>

    @Transaction
    @Query("SELECT * FROM sessions WHERE id = :id")
    fun observeSession(id: Long): Flow<SessionWithPulls?>

    @Query("DELETE FROM sessions")
    suspend fun clearSessions()
}

@Database(
    entities = [SessionEntity::class, PullEntity::class],
    version = 1,
    exportSchema = true,
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun sessionDao(): SessionDao

    companion object {
        fun create(context: Context): AppDatabase =
            Room.databaseBuilder(
                context.applicationContext,
                AppDatabase::class.java,
                "chalkin-sense.db",
            ).build()
    }
}
