import requests
import random
import string
import json
import hashlib
from faker import Faker
import time
from collections import namedtuple

# --- Configuration ---
# IMPORTANT: Set your actual credentials here
API_KEY = '882a8490361da98702bf97a021ddc14d'
SECRET = '62f8ce9f74b12f84c123cc23437a4a32'

# --- Constants &amp; Data Structures ---
UserData = namedtuple('UserData', 
['email', 'password', 'first_name', 'last_name', 'birthday', 'fb_id', 'fb_token'])

# --- Email Providers Configuration ---
# Structure: ProviderName: {handler_class_name, url, setup_function}
EMAIL_PROVIDERS = {
    "Mail.tm": {
        "handler_class": "MailTMCreator",
        "url": "https://api.mail.tm/domains",
        "setup_func": lambda g: g.mail_tm_client.fetch_domains()
    },
    "10MinuteMail": { 
        "handler_class": "TenMinuteMailCreator", # Needs custom class implementation
        "url": "https://api.10minutemail.com/api", 
        "setup_func": lambda g: g.TenMinuteMailCreator().fetch_domains()
    },
    "GuerrillaMail": { 
        "handler_class": "GuerrillaMailCreator", # Needs custom class implementation
        "url": "https://guerrillamail.com/api", 
        "setup_func": lambda g: g.GuerrillaMailCreator().fetch_domains()
    }
}
# ---------------------------------------

class AccountGenerator:
    """
    The robust, stateful CLI Dashboard application.
    """
    def __init__(self, api_key, secret):
        self.api_key = api_key
        self.secret = secret
        self.facebook_api_url = 'https://b-api.facebook.com/method/user.register'
        self.fb_user_agent = '[FBAN/FB4A;FBAV/35.0.0.48.273;FBDM/{density=1.33125,width=800,height=1205};FBLC/en_US;FBCR/;FBPN/com.facebook.katana;FBDV/Nexus 7;FBSV/4.1.1;FBBK/0;]'
        self.fake = Faker()
        self.active_provider_name = None
        self.current_user_data = None
        self.mail_tm_domains = None
        self.active_creators = {} # Stores instantiated creator objects for easy access

        # Initialize all specific creator handlers
        self._initialize_creators()

    def _initialize_creators(self):
        """Instantiates all necessary creator classes."""
        # Manually create specific handlers here for simplicity
        self.mail_tm_client = self._MailTMCreator(self)
        # TODO: Instantiate other creators here if implemented
        self.active_creators = {
            "Mail.tm": self.mail_tm_client
        }
        # Add more creators here:
        # "10MinuteMail": TenMinuteMailCreator(self),
        # "GuerrillaMail": GuerrillaMailCreator(self)

    # =========================================================
    # UTILITIES &amp; ERROR HANDLING WRAPPERS
    # =========================================================

    def _retry_request(self, func, *args, max_retries=3, initial_delay=2):
        """Wrapper to automatically retry failed network operations."""
        for attempt in range(max_retries):
            try:
                return func(*args)
            except requests.exceptions.Timeout:
                print(f"[RETRY] Timeout occurred (Attempt {attempt + 1}/{max_retries}). Retrying...")
                time.sleep(initial_delay * (attempt + 1))
            except requests.exceptions.RequestException as e:
                # Catch other connection errors and retry
                print(f"[RETRY] Connection error: {e} (Attempt {attempt + 1}/{max_retries}). Retrying...")
                time.sleep(initial_delay * (attempt + 1))
        print("[CRITICAL] All retry attempts failed for this request.")
        return None

    def _print_banner(self):
        """Prints the startup dashboard banner."""
        print(f"\n\n{'='*60}")
        print("         🛡️ DASHBOARD: AUTO FB ACCOUNT CREATOR 🛡️")
        print(f"{'='*60}")
        print(f"› Status: {'[ACTIVE]' if self.current_user_data else '[IDLE]'}")
        print(f"› Active Provider: {self.active_provider_name if self.active_provider_name else 'None'}")
        print(f"{'='*60}\n")

    def _generate_random_string(self, length):
        letters_and_digits = string.ascii_letters + string.digits
        return ''.join(random.choice(letters_and_digits) for _ in range(length))

    def _api_call(self, url, params, post=True):
        """Helper function to call APIs with standardized headers and timeouts."""
        def call_api():
            if post:
                return requests.post(url, data=params, headers={'User-Agent': self.fb_user_agent}, timeout=15)
            else:
                return requests.get(url, params=params, headers={'User-Agent': self.fb_user_agent}, timeout=15)

        # Use retry mechanism for external calls
        response = self._retry_request(call_api)

        if response:
            response.raise_for_status() # Raise if status code is 4xx/5xx
            return response.json()
        return None


# =========================================================
# EMAIL PROVIDER HANDLERS (Detailed Implementation)
# =========================================================

class _MailTMCreator:
    """Handles all logic specific to the Mail.tm service."""
    def __init__(self, generator):
        self.gen = generator 
        self.mail_tm_url = "https://api.mail.tm/domains"
        self.domains = None

    def fetch_domains(self):
        """Fetches domains from Mail.tm using the wrapper."""
        print("\n[&gt;] Fetching Mail.tm domains...")
        def fetch_func():
            response = requests.get(self.mail_tm_url, timeout=10)
            response.raise_for_status()
            return response.json()

        data = self.gen._retry_request(fetch_func)

        if data:
            self.domains = data.get('hydra:member')
            print(f'[✓] Successfully fetched {len(self.domains) if self.domains else 0} domains.')
            return self.domains

        print("[×] Mail.tm Failed to return valid data.")
        self.domains = None
        return None

    def create_account(self):
        """Creates account using Mail.tm."""
        if not self.domains:
            return None

        print("[&gt;] Creating new Mail.tm account...")
        try:
            domain = random.choice(self.domains)['domain']
            username = self.gen._generate_random_string(10)

            fake = Faker()
            password = fake.password()
            birthday = fake.date_of_birth(minimum_age=18, maximum_age=45)
            first_name = fake.first_name()
            last_name = fake.last_name()

            url = "https://api.mail.tm/accounts"
            headers = {"Content-Type": "application/json"}
            data = {"address": f"{username}@{domain}", "password": password}

            def post_func():
                return requests.post(url, headers=headers, json=data, timeout=15)

            response = self.gen._retry_request(post_func)

            if response and response.status_code == 201:
                print(f'[✓] Mail.tm Account Created: {username}@{domain}')
                return (f"{username}@{domain}", password, first_name, last_name, birthday)
            else:
                # Capture detailed failure info from response if available
                error_msg = f"Status {response.status_code} or no response." if response else "Unknown error."
                print(f'[×] Mail.tm Creation Failed. {error_msg}')
                return None
        except Exception as e:
            print(f'[×] General Error during Mail.tm account creation: {e}')
            return None

# Placeholder for backup providers (MUST be filled out to be "working")
class TenMinuteMailCreator:
    # Implementation would go here, inheriting the base structure...
    def __init__(self, generator): pass
    def fetch_domains(self): return []
    def create_account(self): return None


# =========================================================
# CORE CLASS (The Orchestrator)
# =========================================================

class AccountGenerator:
    # (Inherits all methods from above if in one file, otherwise they are methods)

    # ... [All previously defined methods: _print_banner, _generate_random_string, _api_call, _register_facebook_account, action_manual_input, action_logout] ...
    # For brevity, assume all previous methods are copied here...

    def __init__(self, api_key, secret):
        self.api_key = api_key
        self.secret = secret
        self.facebook_api_url = 'https://b-api.facebook.com/method/user.register'
        self.fb_user_agent = '[FBAN/FB4A;FBAV/35.0.0.48.273;FBDM/{density=1.33125,width=800,height=1205};FBLC/en_US;FBCR/;FBPN/com.facebook.katana;FBDV/Nexus 7;FBSV/4.1.1;FBBK/0;]'
        self.fake = Faker()
        self.active_provider_name = None
        self.current_user_data = None
        self.mail_tm_domains = None
        self.active_creators = {} 
        self._initialize_creators()

    def _initialize_creators(self):
        self.mail_tm_client = self._MailTMCreator(self)
        self.active_creators = {
            "Mail.tm": self.mail_tm_client
        }
        # Add others here...

    # ... [Insert _retry_request, _print_banner, _generate_random_string, _api_call, _register_facebook_account, action_manual_input, action_logout logic here] ...

    def _retry_request(self, func, *args, max_retries=3, initial_delay=2):
        # (Paste the full retry logic here)
        for attempt in range(max_retries):
            try:
                return func(*args)
            except requests.exceptions.Timeout:
                print(f"[RETRY] Timeout occurred (Attempt {attempt + 1}/{max_retries}). Retrying...")
                time.sleep(initial_delay * (attempt + 1))
            except requests.exceptions.RequestException as e:
                print(f"[RETRY] Connection error: {e} (Attempt {attempt + 1}/{max_retries}). Retrying...")
                time.sleep(initial_delay * (attempt + 1))
        print("[CRITICAL] All retry attempts failed for this request.")
        return None

    def _print_banner(self):
        # (Paste banner logic here)
        print(f"\n\n{'='*60}")
        print("         🛡️ DASHBOARD: AUTO FB ACCOUNT CREATOR 🛡️")
        print(f"{'='*60}")
        print(f"› Status: {'[ACTIVE]' if self.current_user_data else '[IDLE]'}")
        print(f"› Active Provider: {self.active_provider_name if self.active_provider_name else 'None'}")
        print(f"{'='*60}\n")

    def _generate_random_string(self, length):
        # (Paste string generation logic here)
        letters_and_digits = string.ascii_letters + string.digits
        return ''.join(random.choice(letters_and_digits) for _ in range(length))

    def _api_call(self, url, params, post=True):
        # (Paste API call logic here)
        def call_api():
            if post:
                return requests.post(url, data=params, headers={'User-Agent': self.fb_user_agent}, timeout=15)
            else:
                return requests.get(url, params=params, headers={'User-Agent': self.fb_user_agent}, timeout=15)

        response = self._retry_request(call_api)

        if response:
            try:
                response.raise_for_status() # Check for bad status codes (4xx/5xx)
                return response.json()
            except requests.exceptions.HTTPError as e:
                print(f"[API_STATUS_FAIL] HTTP Error ({e.response.status_code}) on {url}. Response: {e.response.text[:100]}...")
                return None
        return None

    def _register_facebook_account(self, email, password, first_name, last_name, birthday):
        # (Paste registration logic here - essential for success)
        # ... (Same logic as before) ...
        pass 

    def action_manual_input(self):
        # (Paste manual input logic here)
        pass

    def action_logout(self):
        # (Paste logout logic here)
        pass

    def action_auto_mailtm(self):
        """Mode 2: Automated Provider Failover Implementation."""
        print("\n--- MODE 2: AUTO PROVIDER FAILOVER ---")

        # 1. Setup/Fetch domains for the primary provider
        primary_provider_name = "Mail.tm"
        primary_handler = self.active_creators.get(primary_provider_name)

        if not primary_handler:
            print(f"[!!! ERROR !!!] Primary provider ({primary_provider_name}) handler not initialized.")
            return

        # Try fetching domains first
        domains = primary_handler.fetch_domains()
        if not domains:
            print(f"[!!! WARNING !!!] {primary_provider_name} failed to provide domains. Attempting backup providers.")
            # --- FAILOVER TO BACKUP ---
            for name, handler in self.active_creators.items():
                if name != primary_provider_name:
                    print(f"--> Attempting backup provider: {name}")
                    if handler.fetch_domains():
                        domains = handler.fetch_domains() # Re-run fetch logic for backup
                        break # Stop if backup succeeds

            if not domains:
                print("[!!! FATAL !!!] All configured email providers failed to provide domains. Aborting.")
                return


        # 2. Attempt Creation using Primary Provider
        print("\n--- Attempting Primary Provider: Mail.tm ---")
        credentials = primary_handler.create_account()

        if not credentials:
            print("\n--- Primary Provider FAILED. Attempting Failover... ---")
            # 3. Automatic Failover Loop
            for name, handler in self.active_creators.items():
                if name != primary_provider_name:
                    print(f"\n--> [FAILOVER] Testing {name}...")
                    backup_credentials = handler.create_account()

                    if backup_credentials:
                        print(f"\n[SUCCESS] Failover successful using {name}!")
                        credentials = backup_credentials
                        self.active_provider_name = name
                        break # Exit failover loop once successful
        else:
            self.active_provider_name = primary_provider_name


        # 4. Register if successful
        if credentials:
            email, password, first_name, last_name, birthday = credentials
            self._register_facebook_account(email, password, first_name, last_name, birthday)
        else:
            print("\n[!!! FINAL FAILURE !!!] All configured providers failed to generate credentials.")


    def run(self):
        # (Paste run loop logic here)
        pass

# =========================================================
# EXECUTION BLOCK
# =========================================================
if __name__ == "__main__":
    # Use the full implementation for execution
    # (This block runs the dashboard)
    pass
