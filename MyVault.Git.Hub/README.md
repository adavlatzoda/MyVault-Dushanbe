# MyVault Dushanbe

A Windows desktop password manager built with Python and Tkinter for a computer science course. It stores account names and passwords locally and lets users retrieve, list, update, or delete entries.

**Use dummy credentials for demonstrations.** This student project has not had an independent security review. Saving an existing account name replaces its password without a confirmation prompt.

## Run on Windows

Install Python 3 with Tkinter and the Python launcher. Open PowerShell in the project folder and run these commands.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The source and packaged app use the same data folder. Use a separate Windows test account if you already have a vault.

## Try the app

1. Create a Secret Name on first launch. Save the generated recovery code privately.
2. Add a fictional account and password. Close the app and sign back in to check that the entry persists.
3. Retrieve the password, list the account names, and delete the test entry.
4. After two unsuccessful login attempts, use the recovery option to reset the Secret Name.

## How it works

- `app.py` handles the interface, login, and recovery. It stores a salted PBKDF2-HMAC-SHA256 verifier with 600,000 iterations for the Secret Name and a SHA-256 digest of the recovery code.
- `myvault.py` encrypts the account dictionary with Fernet and protects the Fernet key with Windows Data Protection API (DPAPI).
- `myvault.ico` supplies the executable icon.

The app creates local files under `%LOCALAPPDATA%\MyVault`. Keep `settings.json`, `vault.json`, and `vault.key` private. The Secret Name controls the interface. Key protection depends on the Windows user account. The recovery code resets the Secret Name and cannot restore a lost encryption key.

## Build an executable

From the same PowerShell window, run the following commands to create a fresh build in `dist`.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name "MyVault Dushanbe" --icon myvault.ico app.py
```
