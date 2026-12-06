package es.chalkin.sense

import android.app.Application
import es.chalkin.sense.data.AppDatabase
import es.chalkin.sense.data.PreferencesRepository
import es.chalkin.sense.data.SessionRepository

class ChalkinSenseApplication : Application() {
    val database by lazy { AppDatabase.create(this) }
    val sessions by lazy { SessionRepository(database.sessionDao()) }
    val preferences by lazy { PreferencesRepository(this) }
}
