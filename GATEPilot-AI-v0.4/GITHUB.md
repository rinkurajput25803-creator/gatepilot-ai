# Publish GATEPilot AI to GitHub (Windows)

Use the clean v0.4 project folder, not the previous ZIP or a copy containing your personal database. Start with a private repository; review the contents before making it public. No credentials are required to run the offline application. Treat any previously shared API key as exposed: revoke it with the provider; do not put it in this repository.

1. Verify Git is installed using `git --version`. If needed, install from https://git-scm.com/downloads/win.
2. In GitHub, create an empty repository named `GATEPilot-AI`. Select **Private** initially. Do not initialize the remote with a README, license or .gitignore because these files already exist locally (license choice is left to you).
3. Open PowerShell at the v0.4 project root, where `README.md` and `.gitignore` are located. Run:

```powershell
git init -b main
git add .
git status --short
git diff --cached --stat
git diff --cached --name-only
```

Inspect staged files. `.env.example` is safe when blank; `.env`, `.venv`, databases, exported history and user documents must not be staged. If a sensitive file is staged, remove it from the index before committing. Never paste tokens into commands or share them in chat. If Git asks for an identity, set your preferred name and GitHub no-reply email for this repository.

```powershell
git commit -m "Release GATEPilot AI v0.4"
git remote add origin https://github.com/YOUR_USERNAME/GATEPilot-AI.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username. Follow Git's normal browser-based sign-in prompt. If `origin` already exists, inspect it with `git remote -v` rather than overwriting an unknown remote. If push fails, do not force-push; review the message.

4. Check the files in the repository and the **Actions** tab. The CI workflow will run backend tests on Python 3.10 and 3.13 and frontend tests on Node 22; remote execution is not yet verified.
5. Add a description: `Local-first GATE DA learning workspace with adaptive planning, persistent mastery, offline practice and optional local AI.` Suggested topics: `fastapi`, `python`, `sqlite`, `adaptive-learning`, `gate-da`, `educational-technology`.
6. If you want a public portfolio repository, review the privacy settings, file contents and commit author information first. Never publish real learning records, documents, or API credentials. Decide on a license before inviting outside reuse.

Official GitHub documentation: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows
