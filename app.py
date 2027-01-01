import tkinter as tk
from tkinter import messagebox
import os
import json
import myvault
import secrets
import hashlib
import hmac

# UNREADABLE SECRET NAME SECTION

def hash_secret_name(secret_name, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    secret_hash = hashlib.pbkdf2_hmac(
        "sha256",
        secret_name.encode(),
        salt,
        600000
    )

    return secret_hash.hex(), salt.hex()


# SETTINGS

data_folder = os.path.join(
    os.environ["LOCALAPPDATA"],
    "MyVault"
)

os.makedirs(data_folder, exist_ok=True)

settings_file = os.path.join(data_folder, "settings.json")

if os.path.exists(settings_file):

    try:
        with open(settings_file, "r") as file:
            settings = json.load(file)

        if not isinstance(settings, dict):
            raise ValueError("Invalid settings format.")

        required_keys = [
            "secret_name_hash",
            "secret_name_salt",
            "recovery_hash"
        ]

        for key in required_keys:
            if key not in settings:
                raise ValueError("Settings file is incomplete.")

        secret_name = None
        recovery_hash = settings["recovery_hash"]

    except (json.JSONDecodeError, OSError, ValueError, KeyError):

        root = tk.Tk()
        root.withdraw()

        messagebox.showerror(
            "MyVault - Settings Error",
            "Your settings file is corrupted or incomplete.\n\n"
            "MyVault cannot continue safely.\n"
            "Your saved vault data has not been deleted."
        )

        root.destroy()
        raise SystemExit

else:
    settings = {}
    secret_name = None
    recovery_hash = None

failed_login_attempts = 0
recovery_button = None

# MYVAULT DESIGN SYSTEM

COLORS = {
    "background": "#0B0F19",
    "sidebar": "#111827",
    "surface": "#182235",
    "surface_hover": "#223049",
    "accent": "#7C6CF0",
    "accent_hover": "#6A5ADD",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "border": "#263449",
    "danger": "#EF4444"
}

FONTS = {
    "title": ("Segoe UI", 24, "bold"),
    "heading": ("Segoe UI", 17, "bold"),
    "body": ("Segoe UI", 11),
    "button": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9)
}

window = tk.Tk()
window.title("MyVault")
window.geometry("1100x700")
window.minsize(900, 600)
window.configure(bg=COLORS["background"])

def create_sidebar():
    sidebar = tk.Frame(
        window,
        bg=COLORS["sidebar"],
        width=230
    )
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    logo = tk.Label(
        sidebar,
        text="MYVAULT",
        font=("Segoe UI", 20, "bold"),
        fg=COLORS["text"],
        bg=COLORS["sidebar"]
    )
    logo.pack(pady=(35, 5))

    subtitle = tk.Label(
        sidebar,
        text="PERSONAL PASSWORD MANAGER",
        font=FONTS["small"],
        fg=COLORS["muted"],
        bg=COLORS["sidebar"]
    )
    subtitle.pack(pady=(0, 35))

    nav_items = [
        ("Dashboard", show_dashboard),
        ("Add Account", show_add_account),
        ("Retrieve Password", show_retrieve_password),
        ("Delete Account", show_delete_account),
        ("View All Accounts", show_all_accounts),
        ("Change Secret Name", show_change_secret_name)
    ]

    for label, command in nav_items:
        button = tk.Button(
            sidebar,
            text=label,
            command=command,
            font=FONTS["body"],
            fg=COLORS["muted"],
            bg=COLORS["sidebar"],
            activebackground=COLORS["surface"],
            activeforeground=COLORS["text"],
            relief="flat",
            bd=0,
            anchor="w",
            padx=25,
            pady=13,
            cursor="hand2"
        )
        button.pack(fill="x", padx=10, pady=2)

    return sidebar

def create_main_area():
    main = tk.Frame(
        window,
        bg=COLORS["background"]
    )
    main.pack(side="left", fill="both", expand=True)

    return main

def create_heading(parent, text):
    heading = tk.Label(
        parent,
        text=text,
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(40, 25))

    return heading

def create_button(parent, text, command):
    button = tk.Button(
        parent,
        text=text,
        command=command,
        font=FONTS["button"],
        fg=COLORS["text"],
        bg=COLORS["accent"],
        activebackground=COLORS["accent_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=18,
        pady=11
    )
    return button


# FIRST-TIME SETUP

def first_time_setup():
    for widget in window.winfo_children():
        widget.destroy()

    title = tk.Label(
        window,
        text="Welcome to MyVault!",
        font=("Arial", 24, "bold"),
        fg="white",
        bg="#1e1e2e"
    )
    title.pack(pady=40)

    instruction = tk.Label(
        window,
        text="Create your secret name to get started.",
        font=("Arial", 12),
        fg="white",
        bg="#1e1e2e"
    )
    instruction.pack(pady=15)

    create_button = tk.Button(
        window,
        text="Create secret name",
        command=show_secret_name_form,
        width=22,
        font=("Arial", 12)
    )
    create_button.pack(pady=20)

def show_secret_name_form():
    for widget in window.winfo_children():
        widget.destroy()

    # Main container
    main = tk.Frame(
        window,
        bg=COLORS["background"]
    )
    main.pack(fill="both", expand=True)

    # Setup card
    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=45,
        pady=35
    )
    card.place(relx=0.5, rely=0.5, anchor="center")

    # Title
    title = tk.Label(
        card,
        text="Create Your Vault",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    title.pack(pady=(0, 10))

    # Instruction
    instruction = tk.Label(
        card,
        text="Your secret name is your login password.\n"
             "You will need it every time you open MyVault.\n"
             "If you forget it, you will need your recovery code.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        justify="center"
    )
    instruction.pack(pady=(0, 25))

    # Input
    secret_entry = tk.Entry(
        card,
        font=FONTS["body"],
        width=30,
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    secret_entry.pack(ipady=10, pady=(0, 15))

    # Recovery information
    recovery_info = tk.Label(
        card,
        text="A recovery code will be generated for you.",
        font=FONTS["small"],
        fg=COLORS["muted"],
        bg=COLORS["surface"]
    )
    recovery_info.pack(pady=8)

    # Message
    message_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["danger"],
        bg=COLORS["surface"],
        justify="center"
    )
    message_label.pack(pady=10)

    # Setup button
    setup_button = create_button(
        card,
        "Create MyVault",
        None
    )
    setup_button.pack(fill="x", pady=(10, 0))

    def create_vault():
        global secret_name, settings, recovery_hash

        new_secret_name = secret_entry.get().strip()

        if not new_secret_name:
            message_label.config(
                text="Please enter a secret name.",
                fg=COLORS["danger"]
            )
            return

        recovery_code = (
            ''.join(secrets.choice("0123456789") for _ in range(6))
            +
            ''.join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                    for _ in range(6))
        )

        recovery_hash = hashlib.sha256(
            recovery_code.encode()
        ).hexdigest()

        secret_hash, secret_salt = hash_secret_name(new_secret_name)

        settings = {
            "secret_name_hash": secret_hash,
            "secret_name_salt": secret_salt,
            "recovery_hash": recovery_hash
        }

        with open(settings_file, "w") as file:
            json.dump(settings, file, indent=4)

        secret_name = new_secret_name

        message_label.config(
            text=f"Your recovery code:\n{recovery_code}\n\n"
                 "Save it somewhere safe!",
            fg=COLORS["text"]
        )

        setup_button.config(state="disabled")

        continue_button = create_button(
            card,
            "Continue to Login",
            show_login_screen
        )
        continue_button.pack(fill="x", pady=(15, 0))

    setup_button.config(command=create_vault)


# LOGIN SCREEN

def show_login_screen():
    global name_entry, message_label, recovery_button

    recovery_button = None

    for widget in window.winfo_children():
        widget.destroy()

    # Main container
    main = tk.Frame(
        window,
        bg=COLORS["background"]
    )
    main.pack(fill="both", expand=True)

    # Login card
    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=45,
        pady=40
    )
    card.place(relx=0.5, rely=0.5, anchor="center")

    # Title
    title = tk.Label(
        card,
        text="Welcome Back",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    title.pack(pady=(0, 10))

    # Subtitle
    instruction = tk.Label(
        card,
        text="Enter your secret name to unlock your vault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"]
    )
    instruction.pack(pady=(0, 25))

    # Input
    name_entry = tk.Entry(
        card,
        font=FONTS["body"],
        width=30,
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    name_entry.pack(ipady=10, pady=(0, 15))

    # Message
    message_label = tk.Label(
        card,
        text="",
        font=FONTS["small"],
        fg=COLORS["danger"],
        bg=COLORS["surface"]
    )
    message_label.pack(pady=5)

    # Login button
    login_button = create_button(
        card,
        "Unlock MyVault",
        login
    )
    login_button.pack(fill="x", pady=(15, 0))


# LOGIN FUNCTION

def login():
    global failed_login_attempts, recovery_button

    print("LOGIN FUNCTION RUNNING")

    user_name = name_entry.get()

    stored_salt = bytes.fromhex(settings["secret_name_salt"])
    entered_hash, _ = hash_secret_name(user_name, stored_salt)

    if hmac.compare_digest(entered_hash, settings["secret_name_hash"]):
        failed_login_attempts = 0
        show_dashboard()

    else:
        failed_login_attempts += 1

        print("WRONG SECRET NAME DETECTED")

        message_label.config(
            text="Incorrect secret name. Try again.",
            fg=COLORS["danger"]
        )

        if failed_login_attempts >= 2 and recovery_button is None:

            recovery_button = tk.Button(
                name_entry.master,
                text="Forgot Secret Name?",
                command=show_recovery_screen,
                font=FONTS["button"],
                fg=COLORS["text"],
                bg=COLORS["surface_hover"],
                activebackground=COLORS["accent"],
                activeforeground=COLORS["text"],
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=20,
                pady=10,
                highlightthickness=1,
                highlightbackground=COLORS["border"]
            )

            recovery_button.pack(fill="x", pady=(12, 0))

# DASHBOARD

def show_dashboard():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Dashboard",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="Manage your saved accounts and passwords.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 35))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=30,
        pady=25
    )
    card.pack(fill="x", padx=45)

    card_title = tk.Label(
        card,
        text="Your Vault",
        font=FONTS["heading"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    card_title.pack(anchor="w", pady=(0, 8))

    card_description = tk.Label(
        card,
        text="Your password manager is ready.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"]
    )
    card_description.pack(anchor="w", pady=(0, 20))

    actions = [
        ("Add New Account", show_add_account),
        ("Retrieve Password", show_retrieve_password),
        ("Delete Account", show_delete_account),
        ("View All Accounts", show_all_accounts),
        ("Change Secret Name", show_change_secret_name)
    ]

    for text, command in actions:
        button = create_button(card, text, command)
        button.pack(fill="x", pady=6)


# ADD ACCOUNT

def show_add_account():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Add New Account",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="Save a new account to your vault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 30))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=30,
        pady=25
    )
    card.pack(fill="x", padx=45)

    account_label = tk.Label(
        card,
        text="Account Name",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    account_label.pack(anchor="w", pady=(0, 7))

    account_entry = tk.Entry(
        card,
        font=FONTS["body"],
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    account_entry.pack(fill="x", ipady=10, pady=(0, 20))

    password_label = tk.Label(
        card,
        text="Password",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    password_label.pack(anchor="w", pady=(0, 7))

    password_entry = tk.Entry(
        card,
        font=FONTS["body"],
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0,
        show="*"
    )
    password_entry.pack(fill="x", ipady=10, pady=(0, 15))

    message_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["danger"],
        bg=COLORS["surface"]
    )
    message_label.pack(pady=10)

    def save_new_account():
        account = account_entry.get().strip()
        password = password_entry.get()

        if not account or not password.strip():
            message_label.config(
                text="Please enter both account name and password.",
                fg=COLORS["danger"]
            )
            return

        myvault.add_account(account, password)

        message_label.config(
            text="Account saved successfully!",
            fg="#22C55E"
        )

        account_entry.delete(0, tk.END)
        password_entry.delete(0, tk.END)

    save_button = create_button(
        card,
        "Save Account",
        save_new_account
    )
    save_button.pack(fill="x", pady=5)

    back_button = tk.Button(
        card,
        text="Back to Dashboard",
        command=show_dashboard,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        activebackground=COLORS["surface_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=12)


# RETRIEVE PASSWORD

def show_retrieve_password():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Retrieve Password",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="Access a password saved in your vault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 30))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=30,
        pady=25
    )
    card.pack(fill="x", padx=45)

    account_label = tk.Label(
        card,
        text="Account Name",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    account_label.pack(anchor="w", pady=(0, 7))

    account_entry = tk.Entry(
        card,
        font=FONTS["body"],
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    account_entry.pack(fill="x", ipady=10, pady=(0, 20))

    result_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"],
        wraplength=550
    )
    result_label.pack(pady=15)

    def retrieve_password():
        account = account_entry.get().strip()

        if not account:
            result_label.config(
                text="Please enter an account name.",
                fg=COLORS["danger"]
            )
            return

        try:
            password = myvault.get_password(account)

        except Exception as error:
            result_label.config(
                text=str(error),
                fg=COLORS["danger"]
            )
            return

        if password is not None:
            result_label.config(
                text=f"Password: {password}",
                fg="#22C55E"
            )
        else:
            result_label.config(
                text="Account not found.",
                fg=COLORS["danger"]
            )

    retrieve_button = create_button(
        card,
        "Retrieve Password",
        retrieve_password
    )
    retrieve_button.pack(fill="x", pady=5)

    back_button = tk.Button(
        card,
        text="Back to Dashboard",
        command=show_dashboard,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        activebackground=COLORS["surface_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=12)


# DELETE ACCOUNT

def show_delete_account():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Delete Account",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="Remove an account from your password vault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 30))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=30,
        pady=25
    )
    card.pack(fill="x", padx=45)

    warning = tk.Label(
        card,
        text="Warning: This action cannot be undone.",
        font=FONTS["body"],
        fg=COLORS["danger"],
        bg=COLORS["surface"]
    )
    warning.pack(anchor="w", pady=(0, 20))

    account_label = tk.Label(
        card,
        text="Account Name",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    account_label.pack(anchor="w", pady=(0, 7))

    account_entry = tk.Entry(
        card,
        font=FONTS["body"],
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    account_entry.pack(fill="x", ipady=10, pady=(0, 15))

    result_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    result_label.pack(pady=12)

    def delete_selected_account():
        account = account_entry.get().strip()

        if not account:
            result_label.config(
                text="Please enter an account name.",
                fg=COLORS["danger"]
            )
            return

        try:
            deleted = myvault.delete_account(account)

        except Exception:
            result_label.config(
                text="Unable to access your vault. Please check your vault files.",
                fg=COLORS["danger"]
            )
            return

        if deleted:
            result_label.config(
                text="Account deleted successfully!",
                fg="#22C55E"
            )
            account_entry.delete(0, tk.END)

        else:
            result_label.config(
                text="Account not found.",
                fg=COLORS["danger"]
            )

    delete_button = tk.Button(
        card,
        text="Delete Account",
        command=delete_selected_account,
        font=FONTS["button"],
        fg="white",
        bg=COLORS["danger"],
        activebackground="#DC2626",
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        pady=11
    )
    delete_button.pack(fill="x", pady=5)

    back_button = tk.Button(
        card,
        text="Back to Dashboard",
        command=show_dashboard,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        activebackground=COLORS["surface_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=12)

# VIEW ALL ACCOUNTS

def show_all_accounts():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Saved Accounts",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="View all accounts stored in your vault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 30))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=25,
        pady=20
    )
    card.pack(fill="both", expand=True, padx=45, pady=(0, 35))

    try:
        accounts = myvault.get_accounts()

    except Exception:
        error_label = tk.Label(
            card,
            text="Unable to access your vault. Please check your vault files.",
            font=FONTS["body"],
            fg=COLORS["danger"],
            bg=COLORS["surface"],
            wraplength=550
        )
        error_label.pack(pady=30)

        accounts = None

    if accounts is not None:

        count_label = tk.Label(
            card,
            text=f"{len(accounts)} saved account(s)",
            font=FONTS["body"],
            fg=COLORS["muted"],
            bg=COLORS["surface"]
        )
        count_label.pack(anchor="w", pady=(0, 15))

        if accounts:
            for account in accounts:
                account_row = tk.Frame(
                    card,
                    bg=COLORS["background"],
                    padx=15,
                    pady=12
                )
                account_row.pack(fill="x", pady=4)

                account_label = tk.Label(
                    account_row,
                    text=account,
                    font=FONTS["body"],
                    fg=COLORS["text"],
                    bg=COLORS["background"]
                )
                account_label.pack(side="left")

        else:
            empty_label = tk.Label(
                card,
                text="No accounts saved yet.",
                font=FONTS["body"],
                fg=COLORS["muted"],
                bg=COLORS["surface"]
            )
            empty_label.pack(pady=30)

    back_button = tk.Button(
        main,
        text="Back to Dashboard",
        command=show_dashboard,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"],
        activebackground=COLORS["surface"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=(0, 20))


# CHANGE SECRET NAME

def show_change_secret_name():
    for widget in window.winfo_children():
        widget.destroy()

    create_sidebar()
    main = create_main_area()

    heading = tk.Label(
        main,
        text="Change Secret Name",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["background"]
    )
    heading.pack(anchor="w", padx=45, pady=(45, 5))

    subtitle = tk.Label(
        main,
        text="Update the name you use to unlock MyVault.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["background"]
    )
    subtitle.pack(anchor="w", padx=47, pady=(0, 30))

    card = tk.Frame(
        main,
        bg=COLORS["surface"],
        padx=30,
        pady=25
    )
    card.pack(fill="x", padx=45)

    name_label = tk.Label(
        card,
        text="New Secret Name",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    name_label.pack(anchor="w", pady=(0, 7))

    new_name_entry = tk.Entry(
        card,
        font=FONTS["body"],
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0
    )
    new_name_entry.pack(fill="x", ipady=10, pady=(0, 15))

    result_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    result_label.pack(pady=12)

    def save_new_secret_name():
        global secret_name

        new_name = new_name_entry.get().strip()

        if not new_name:
            result_label.config(
                text="Please enter a secret name.",
                fg=COLORS["danger"]
            )
            return

        secret_hash, secret_salt = hash_secret_name(new_name)

        settings["secret_name_hash"] = secret_hash
        settings["secret_name_salt"] = secret_salt

        try:
            with open(settings_file, "w") as file:
                json.dump(settings, file, indent=4)

        except OSError:
            result_label.config(
                text="Unable to save your new secret name. Please try again.",
                fg=COLORS["danger"]
            )
            return

        secret_name = new_name

        result_label.config(
            text="Secret name changed successfully!",
            fg="#22C55E"
        )
        new_name_entry.delete(0, tk.END)

    save_button = create_button(
        card,
        "Save New Secret Name",
        save_new_secret_name
    )
    save_button.pack(fill="x", pady=5)

    back_button = tk.Button(
        card,
        text="Back to Dashboard",
        command=show_dashboard,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        activebackground=COLORS["surface_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=12)


# RECOVERY SCREEN

def show_recovery_screen():
    global failed_login_attempts

    for widget in window.winfo_children():
        widget.destroy()

    # Main centered container
    container = tk.Frame(
        window,
        bg=COLORS["background"]
    )
    container.place(relx=0.5, rely=0.5, anchor="center")

    # Logo
    logo = tk.Label(
        container,
        text="MYVAULT",
        font=("Segoe UI", 22, "bold"),
        fg=COLORS["accent"],
        bg=COLORS["background"]
    )
    logo.pack(pady=(0, 12))

    # Recovery card
    card = tk.Frame(
        container,
        bg=COLORS["surface"],
        padx=40,
        pady=35
    )
    card.pack()

    heading = tk.Label(
        card,
        text="Recover Your Account",
        font=FONTS["title"],
        fg=COLORS["text"],
        bg=COLORS["surface"]
    )
    heading.pack(pady=(0, 10))

    subtitle = tk.Label(
        card,
        text="Enter your recovery code to reset your secret name.",
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        wraplength=350,
        justify="center"
    )
    subtitle.pack(pady=(0, 25))

    instruction = tk.Label(
        card,
        text="RECOVERY CODE",
        font=FONTS["small"],
        fg=COLORS["muted"],
        bg=COLORS["surface"]
    )
    instruction.pack(anchor="w", pady=(0, 8))

    recovery_entry = tk.Entry(
        card,
        font=("Segoe UI", 13),
        bg=COLORS["background"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0,
        width=32
    )
    recovery_entry.pack(fill="x", ipady=12, pady=(0, 15))
    recovery_entry.focus_set()

    result_label = tk.Label(
        card,
        text="",
        font=FONTS["body"],
        fg=COLORS["danger"],
        bg=COLORS["surface"]
    )
    result_label.pack(pady=8)

    def verify_recovery_code():
        global failed_login_attempts

        entered_code = recovery_entry.get().strip()

        entered_hash = hashlib.sha256(
            entered_code.encode()
        ).hexdigest()

        if hmac.compare_digest(
            entered_hash,
            settings["recovery_hash"]
        ):
            failed_login_attempts = 0
            show_new_secret_name_screen()

        else:
            result_label.config(
                text="Incorrect recovery code. Try again.",
                fg=COLORS["danger"]
            )

    verify_button = create_button(
        card,
        "Verify Recovery Code",
        verify_recovery_code
    )
    verify_button.pack(fill="x", pady=(12, 8))

    back_button = tk.Button(
        card,
        text="Back to Login",
        command=show_login_screen,
        font=FONTS["body"],
        fg=COLORS["muted"],
        bg=COLORS["surface"],
        activebackground=COLORS["surface_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        cursor="hand2"
    )
    back_button.pack(pady=(10, 0))


# CREATE NEW SECRET NAME AFTER RECOVERY

def show_new_secret_name_screen():
    for widget in window.winfo_children():
        widget.destroy()

    title = tk.Label(
        window,
        text="Create a New Secret Name",
        font=("Arial", 24, "bold"),
        fg="white",
        bg="#1e1e2e"
    )
    title.pack(pady=40)

    instruction = tk.Label(
        window,
        text="Enter your new secret name:",
        font=("Arial", 12),
        fg="white",
        bg="#1e1e2e"
    )
    instruction.pack(pady=10)

    new_name_entry = tk.Entry(
        window,
        font=("Arial", 14),
        width=30
    )
    new_name_entry.pack(pady=15)

    result_label = tk.Label(
        window,
        text="",
        font=("Arial", 11),
        fg="red",
        bg="#1e1e2e"
    )
    result_label.pack(pady=10)

    def save_new_name():
        global secret_name

        new_name = new_name_entry.get().strip()

        if not new_name:
            result_label.config(
                text="Please enter a new secret name.",
                fg="red"
            )
            return

        secret_hash, secret_salt = hash_secret_name(new_name)

        settings["secret_name_hash"] = secret_hash
        settings["secret_name_salt"] = secret_salt

        with open(settings_file, "w") as file:
            json.dump(settings, file, indent=4)

        secret_name = new_name

        result_label.config(
            text="Secret name updated successfully!",
            fg="green"
        )

        save_button.config(state="disabled")

        continue_button = tk.Button(
            window,
            text="Continue to Login",
            command=show_login_screen,
            width=25
        )
        continue_button.pack(pady=10)

    save_button = tk.Button(
        window,
        text="Save New Secret Name",
        command=save_new_name,
        width=25
    )
    save_button.pack(pady=10)


# START APPLICATION

if not os.path.exists(settings_file):
    first_time_setup()
else:
    show_login_screen()

window.mainloop()