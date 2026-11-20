"""Ignored local-only SQL connection factory. Never consult Azure/environment targets."""
from pathlib import Path
import pyodbc

INSTANCE = 'EmeraldRSJM_M3_20261115'
DATABASE = 'EmeraldRSJM_M57_OutboxDiag_Disposable_20261119'
ROOT = Path(__file__).resolve().parent


def connect(*, master=False, autocommit=False):
    database = 'master' if master else DATABASE
    connection = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        f'SERVER=(localdb)\\{INSTANCE};DATABASE={database};'
        'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;'
        'Connection Timeout=15;', autocommit=autocommit)
    row = connection.cursor().execute(
        "SELECT CONVERT(nvarchar(128),SERVERPROPERTY('InstanceName')),"
        "CONVERT(int,SERVERPROPERTY('IsLocalDB')),DB_NAME()"
    ).fetchone()
    # SQL reports an internal LOCALDB# identifier, not SqlLocalDB's friendly name.
    # The target above is a fixed user-owned instance; there is no env/remote fallback.
    if not (row[0] or '').upper().startswith('LOCALDB#') or row[1] != 1 or row[2] != database:
        connection.close()
        raise RuntimeError('Refusing connection outside the dedicated local database')
    return connection
