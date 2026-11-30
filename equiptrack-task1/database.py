import sqlite3
from contextlib import closing

from flask import current_app


def connect():
    connection = sqlite3.connect(current_app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    return connection


def get_user(username):
    with closing(connect()) as connection:
        return connection.execute(
            "SELECT id, username, password_hash, role, active, display_name FROM users WHERE username = ?",
            (username,),
        ).fetchone()


def list_equipment():
    with closing(connect()) as connection:
        return connection.execute(
            "SELECT asset_code, name, category, location, restricted, available FROM equipment ORDER BY asset_code"
        ).fetchall()


def get_booking(reference):
    with closing(connect()) as connection:
        return connection.execute(
            """
            SELECT 'B' || b.id AS reference, b.requester_id, u.username AS owner,
                   e.asset_code, e.name AS equipment_name, b.start_date, b.end_date,
                   b.purpose, b.status
            FROM bookings AS b
            JOIN users AS u ON u.id = b.requester_id
            JOIN equipment AS e ON e.id = b.equipment_id
            WHERE 'B' || b.id = ?
            """,
            (reference,),
        ).fetchone()


def get_user_bookings(user_id):
    with closing(connect()) as connection:
        return connection.execute(
            """
            SELECT 'B' || b.id AS reference, e.asset_code,
                   e.name AS equipment_name, b.start_date, b.end_date,
                   b.purpose, b.status
            FROM bookings AS b
            JOIN equipment AS e ON e.id = b.equipment_id
            WHERE b.requester_id = ?
            ORDER BY b.id
            """,
            (user_id,),
        ).fetchall()


def get_pending_restricted_bookings():
    with closing(connect()) as connection:
        return connection.execute(
            """
            SELECT 'B' || b.id AS reference, u.username AS owner,
                   e.asset_code, e.name AS equipment_name, b.purpose, b.status
            FROM bookings AS b
            JOIN users AS u ON u.id = b.requester_id
            JOIN equipment AS e ON e.id = b.equipment_id
            WHERE b.status = 'Pending' AND e.restricted = 1
            ORDER BY b.id
            """
        ).fetchall()


def decide_pending_restricted_booking(reference, decision, manager_id):
    with closing(connect()) as connection:
        cursor = connection.execute(
            """
            UPDATE bookings
            SET status = ?, decided_by = ?, decided_at = CURRENT_TIMESTAMP
            WHERE 'B' || id = ?
              AND status = 'Pending'
              AND equipment_id IN (
                  SELECT id FROM equipment WHERE restricted = 1
              )
            """,
            (decision, manager_id, reference),
        )
        connection.commit()
        return cursor.rowcount == 1
