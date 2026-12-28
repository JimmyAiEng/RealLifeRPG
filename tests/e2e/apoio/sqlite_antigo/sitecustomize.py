"""Faz o Python do teste se apresentar com um SQLite que tem o defeito do WAL."""

import sqlite3

vars(sqlite3).update(sqlite_version="3.45.1", sqlite_version_info=(3, 45, 1))
