import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "data" / "equiptrack.db"

USERS = [
    ("riley", "scrypt:32768:8:1$qv7pqqavhUVWtknt$c019c768200ea6ea91085b8e99551d9be8da71c9a6d07ce74b802336d00538e11ae6bc5d4f860f2e6bc66785b5c406a32a53cd837c1879be809896d9464fc689", "Requester", 1, "Riley Chen"),
    ("jordan", "scrypt:32768:8:1$a4bw0anE79mbKdNy$1f14aba67b73dae8fc4f69f27596bcb63401136552ceeeb55119f3d8688846afdee618213c221ddb1504fb06031d1252e63994811c98f8eceb3dd862e74af8e9", "Requester", 1, "Jordan Malik"),
    ("taylor", "scrypt:32768:8:1$trm7zmwvPQMHi6rB$9d30c4626e7c5831c4be2f5ff44666eccf26411e3cb8246e7fd020a083952aad61137ab8c9fce60b03dc2c7e207721cd47c868f89c8a88e6eacf656798567797", "Technician", 1, "Taylor Singh"),
    ("devon", "scrypt:32768:8:1$ESvB4rwpcFzRiKAA$056bcdf5c2dc48870b2aa3a0954189a75b6f47620a3863fdd71ccd46ff1789985cd63e54314e99ce3a5197a54c551f4dd860eb79903ab19aa20b2b3bfce3f07b", "Technician", 1, "Devon Price"),
    ("morgan", "scrypt:32768:8:1$9auOqu5x4arzuHbg$b6c054d94d037e50428e9c33ddec4c3d5ec4d98693139945ecd9481a12f0bda73beab8fcc8accbd84909fb619ee0726b08040ff4b0a7cc5ee1fe2123055b7772", "OperationsManager", 1, "Morgan Reed"),
    ("casey", "scrypt:32768:8:1$jXYKnhw0YjK8xSWn$bb3cea883af52f49e972c16e1e7928546ccb8db8a169b0bf3ec0f443eb02eec8da618720e3aa6360fe83f2368d2a3006c81e3131b4f2aba19456a2d12ad429f6", "AccountAdministrator", 1, "Casey Evans"),
    ("sam", "scrypt:32768:8:1$7y1NgC6Fisd5bg5D$2257c15bab7132d1dc2bb404e86b1dff3538f02077ae48bfe8fe575350e38441f5a6aa53930d3c282897824635b8bbf160ec81f96732bc214dab879071c152cd", "Requester", 0, "Sam Ward"),
]


def initialise_database():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    if DATABASE.exists():
        DATABASE.unlink()
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    cursor.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            active INTEGER NOT NULL,
            display_name TEXT NOT NULL
        );
        CREATE TABLE equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            restricted INTEGER NOT NULL,
            available INTEGER NOT NULL
        );
        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_id INTEGER NOT NULL,
            equipment_id INTEGER NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            purpose TEXT NOT NULL,
            status TEXT NOT NULL,
            decided_by INTEGER,
            decision_note TEXT,
            created_at TEXT NOT NULL,
            decided_at TEXT,
            FOREIGN KEY (requester_id) REFERENCES users(id),
            FOREIGN KEY (equipment_id) REFERENCES equipment(id)
        );
        CREATE TABLE faults (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_id INTEGER NOT NULL,
            equipment_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL,
            assigned_technician_id INTEGER,
            maintenance_notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (reporter_id) REFERENCES users(id),
            FOREIGN KEY (equipment_id) REFERENCES equipment(id),
            FOREIGN KEY (assigned_technician_id) REFERENCES users(id)
        );
    """)
    cursor.executemany(
        "INSERT INTO users (username, password_hash, role, active, display_name) VALUES (?, ?, ?, ?, ?)",
        USERS,
    )
    cursor.executemany(
        "INSERT INTO equipment (asset_code, name, category, location, restricted, available) VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("CAM-104", "Thermal Imaging Camera", "Imaging", "Workshop A", 0, 1),
            ("OSC-220", "Digital Oscilloscope", "Electronics", "Lab 2", 0, 1),
            ("LAS-310", "Alignment Laser", "Optical Systems", "Secure Store", 1, 1),
            ("DRN-415", "Survey Drone", "Field Equipment", "Flight Store", 1, 1),
            ("VIB-108", "Vibration Analyser", "Diagnostics", "Calibration", 0, 0),
        ],
    )
    user_ids = {row[1]: row[0] for row in cursor.execute("SELECT id, username FROM users")}
    asset_ids = {row[1]: row[0] for row in cursor.execute("SELECT id, asset_code FROM equipment")}
    cursor.executemany(
        """INSERT INTO bookings
           (requester_id, equipment_id, start_date, end_date, purpose, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [
            (user_ids["riley"], asset_ids["CAM-104"], "2026-10-05", "2026-10-06", "Inspect heat loss", "Approved", "2026-09-01T09:00:00"),
            (user_ids["riley"], asset_ids["LAS-310"], "2026-10-10", "2026-10-10", "Optical alignment", "Pending", "2026-09-02T10:15:00"),
            (user_ids["jordan"], asset_ids["OSC-220"], "2026-10-07", "2026-10-08", "Signal testing", "Pending", "2026-09-03T11:30:00"),
            (user_ids["jordan"], asset_ids["DRN-415"], "2026-10-12", "2026-10-12", "External survey", "Rejected", "2026-09-04T14:20:00"),
            (user_ids["riley"], asset_ids["VIB-108"], "2026-08-20", "2026-08-20", "Motor inspection", "Completed", "2026-08-10T08:40:00"),
            (user_ids["jordan"], asset_ids["CAM-104"], "2026-09-20", "2026-09-20", "Building inspection", "Cancelled", "2026-08-25T15:00:00"),
        ],
    )
    cursor.executemany(
        """INSERT INTO faults
           (reporter_id, equipment_id, description, status, assigned_technician_id, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [
            (user_ids["riley"], asset_ids["CAM-104"], "Thermal image freezes after capture", "Open", user_ids["taylor"], "2026-09-05T09:10:00"),
            (user_ids["jordan"], asset_ids["OSC-220"], "Channel two calibration drifts", "Open", user_ids["devon"], "2026-09-05T10:20:00"),
        ],
    )
    connection.commit()
    connection.close()
    print(f"EquipTrack database created at {DATABASE}")


if __name__ == "__main__":
    initialise_database()
