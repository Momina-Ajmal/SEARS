import pyodbc

DRIVER = "ODBC Driver 18 for SQL Server"
SERVER = "DESKTOP-RMJFI13"
DATABASE = "SEARS_DB"

CONNECTION_STRING = (
    f"DRIVER={{{DRIVER}}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def get_connection():
    """Open and return a new connection to SEARS_DB."""
    return pyodbc.connect(CONNECTION_STRING)