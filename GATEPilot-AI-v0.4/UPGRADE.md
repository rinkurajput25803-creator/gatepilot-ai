# Upgrade from v0.3 (Windows)

1. Stop the old backend with Ctrl+C. Keep its folder and all data as a backup.
2. Extract v0.4 into a separate directory. Open the inner `GATEPilot-AI-v0.4` folder, not an outer Downloads folder. It must contain `backend`, `frontend`, and `README.md`.
3. If preserving progress, copy the old `data/gatepilot.db` to the new `data/` directory with both servers stopped. If you configured a different `DATABASE_URL`, locate the actual database first. Do not copy exposed credentials. SQLite table creation adds the new tables without modifying existing table definitions; this is not a versioned migration system. Keep the backup until you have verified your own data.
4. Run the README quickstart commands. Use a fresh virtual environment in the new folder. If no existing account was copied, register a new local account.
5. Verify the dashboard, generate practice, answer one question, wait for “Saved to database”, refresh, and resume. Verify your old notes and history if copied.
6. Start with offline mode. API credentials belong only in a private backend `.env` file. Revoke any previously exposed key. Keep `.env.example` blank.

If a path error occurs, use `Get-Location` and `Get-ChildItem` to verify that the current PowerShell directory is `backend` before invoking `.\.venv\Scripts\python.exe`. The old v0.3 project remains available if you need to roll back; do not overwrite its database with the new copy.
