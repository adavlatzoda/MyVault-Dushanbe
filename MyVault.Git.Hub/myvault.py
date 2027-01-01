import json
import os
import ctypes
from ctypes import wintypes
from cryptography.fernet import Fernet


# ==============================
# STORAGE LOCATIONS
# ==============================

data_folder = os.path.join(
    os.environ["LOCALAPPDATA"],
    "MyVault"
)

os.makedirs(data_folder, exist_ok=True)

vault_file = os.path.join(data_folder, "vault.json")
key_file = os.path.join(data_folder, "vault.key")


# ==============================
# WINDOWS DATA PROTECTION
# ==============================

class DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte))
    ]


def make_blob(data):
    buffer = ctypes.create_string_buffer(data)

    blob = DATA_BLOB(
        len(data),
        ctypes.cast(
            buffer,
            ctypes.POINTER(ctypes.c_byte)
        )
    )

    return blob, buffer


def protect_key(key):
    input_blob, input_buffer = make_blob(key)
    output_blob = DATA_BLOB()

    success = ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(input_blob),
        "MyVault Encryption Key",
        None,
        None,
        None,
        0,
        ctypes.byref(output_blob)
    )

    if not success:
        raise ctypes.WinError()

    try:
        return ctypes.string_at(
            output_blob.pbData,
            output_blob.cbData
        )

    finally:
        ctypes.windll.kernel32.LocalFree(
            ctypes.cast(
                output_blob.pbData,
                ctypes.c_void_p
            )
        )


def unprotect_key(protected_key):
    input_blob, input_buffer = make_blob(protected_key)
    output_blob = DATA_BLOB()

    success = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(input_blob),
        None,
        None,
        None,
        None,
        0,
        ctypes.byref(output_blob)
    )

    if not success:
        raise ctypes.WinError()

    try:
        return ctypes.string_at(
            output_blob.pbData,
            output_blob.cbData
        )

    finally:
        ctypes.windll.kernel32.LocalFree(
            ctypes.cast(
                output_blob.pbData,
                ctypes.c_void_p
            )
        )


# ==============================
# ENCRYPTION KEY
# ==============================

_cipher = None


def get_cipher():
    global _cipher

    if _cipher is not None:
        return _cipher

    if os.path.exists(key_file):

        try:
            with open(key_file, "rb") as file:
                protected_key = file.read()

            key = unprotect_key(protected_key)

        except Exception as error:
            raise RuntimeError(
                "Your encryption key is corrupted or cannot be accessed. "
                "Your saved vault data has not been deleted."
            ) from error

    else:

        if os.path.exists(vault_file):
            raise FileNotFoundError(
                "Your encryption key is missing. "
                "Your existing vault cannot be decrypted."
            )

        key = Fernet.generate_key()

        protected_key = protect_key(key)

        with open(key_file, "wb") as file:
            file.write(protected_key)

    _cipher = Fernet(key)

    return _cipher


# ==============================
# VAULT STORAGE
# ==============================

def load_vault():

    if not os.path.exists(vault_file):
        return {}

    try:
        with open(vault_file, "r") as file:
            encrypted_data = json.load(file)

        if not isinstance(encrypted_data, str):
            raise ValueError("Invalid vault format.")

        decrypted_data = get_cipher().decrypt(
            encrypted_data.encode()
        )

        vault = json.loads(decrypted_data.decode())

        if not isinstance(vault, dict):
            raise ValueError("Invalid vault structure.")

        return vault

    except json.JSONDecodeError:
        raise ValueError(
            "Your vault file is corrupted or empty. "
            "Your saved data has not been deleted."
        )

    except RuntimeError:
        raise

    except Exception as error:
        raise RuntimeError(
            f"Unable to load your vault: {error}"
        ) from error


def save_vault(vault):

    data = json.dumps(vault).encode()

    encrypted_data = get_cipher().encrypt(data)

    with open(vault_file, "w") as file:
        json.dump(encrypted_data.decode(), file)


# ==============================
# ACCOUNT FUNCTIONS
# ==============================

def get_password(account):

    vault = load_vault()

    return vault.get(account)


def add_account(account, password):

    vault = load_vault()

    vault[account] = password

    save_vault(vault)


def delete_account(account):

    vault = load_vault()

    if account in vault:

        del vault[account]

        save_vault(vault)

        return True

    return False


def get_accounts():

    vault = load_vault()

    accounts = list(vault.keys())

    accounts.sort()

    return accounts