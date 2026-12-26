import requests
import random
import string
import json
import hashlib
from faker import Faker
import time
from collections import namedtuple

# --- Constants & Data Structures ---
# Define a structure to hold all generated user data cleanly
UserData = namedtuple('UserData', 
    ['email', 'password', 'first_name', 'last_name', 'birthday', 'fb_id', 'fb_token']
)

# --- Email Providers Configuration ---
EMAIL_PROVIDERS = {
    "Mail.tm": {
        "url": "https://api.mail.tm/domains",
        "creator_func": "MailTM", # Reference to the specific class/method handling it
        "fallback_domains": []
    },
    "10MinuteMail": { # Placeholder - requires its own API integration logic
        "url": "https://api.10minutemail.com/api", 
        "creator_func": "10Min",
        "fallback_domains": []
    },
    "GuerrillaMail": { # Placeholder
        "url": "https://guerrillamail.com/api", 
        "creator_func": "Guerrilla",
        "fallback_domains": []
    }
}
# ---------------------------------------


class AccountGenerator:
    """
    CLI Dashboard application managing account creation, registration, and state.
    """
    def __init__(self, api_key, secret):
        self.api_key = api_key
        self.secret = secret
        self.facebook_api_url = 'https://b-api.facebook.com/method/user.register'
        self.fb_user_agent = '[FBAN/FB4A;FBAV/35.0.0.48.273;FBDM/{density=1.33125,width=800,height=1205};FBLC/en_US;FBCR/;FBPN/com.facebook.katana;FBDV/Nexus 7;FBSV/4.1.1;FBBK/0;]'

        self.fake = Faker()
        self.active_provider_name = None
        self.current_user_data = None

        # --- Dynamic Data Caches ---
        self.mail_tm_domains = None
        self.mail_tm_client = self._MailTMCreator() # Instance of the handler for Mail.tm

    # =========================================================
    # 1. BANNER & UTILITY FUNCTIONS
    # =========================================================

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

    # =========================================================
    # 2. EMAIL PROVIDER HANDLERS (The core logic for redundancy)
    # =========================================================

    class _MailTMCreator:
        """Handles all logic specific to the Mail.tm service."""
        def __init__(self, generator):
            self.gen = generator
            self.mail_tm_url = "https://api.mail.tm/domains"
            self.domains = None

        def fetch_domains(self):
            """Fetches domains from Mail.tm."""
            print("[>] Fetching Mail.tm domains...")
            try:
                response = requests.get(self.mail_tm_url, timeout=10)
                response.raise_for_status() 
                data = response.json()
                self.domains = data.get('hydra:member')
                print(f"[✓] Successfully fetched {len(self.domains) if self.domains else 0} domains.")
            except requests.exceptions.RequestException as e:
                print(f"[×] Mail.tm API Error: Could not fetch domains. Error: {e}")
                self.domains = None
            return self.domains

        def create_account(self):
            """Creates account using Mail.tm."""
            if not self.domains:
                print("[!] Error: Domain list is unavailable for Mail.tm.")
                return None

            print("[>] Creating new Mail.tm account...")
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

                response = requests.post(url, headers=headers, json=data, timeout=15)
                response.raise_for_status()

                print(f'[✓] Mail.tm Account Created: {username}@{domain}')
                return f"{username}@{domain}", password, first_name, last_name, birthday
            except requests.exceptions.RequestException as e:
                print(f'[×] Mail.tm Service Error: Failed to create account. Error: {e}')
                return None
            except Exception as e:
                print(f'[×] General Error during Mail.tm account creation: {e}')
                return None

    # =========================================================
    # 3. CORE FUNCTIONALITY
    # =========================================================

    def _api_call(self, url, params, post=True):
        """Helper function to call APIs."""
        headers = {'User-Agent': self.fb_user_agent}
        try:
            if post:
                response = requests.post(url, data=params, headers=headers, timeout=15)
            else:
                response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"[!!] API Call Error accessing {url}: {e}")
            return None

    def _register_facebook_account(self, email, password, first_name, last_name, birthday):
        """Registers the generated email/credentials on Facebook."""
        print("\n--- Starting Facebook Registration Process ---")
        gender = random.choice(['M', 'F'])

        # (Full registration logic copied from previous version for brevity...)
        req = {
            'api_key': self.api_key, 'attempt_login': True, 'birthday': birthday.strftime('%Y-%m-%d'), 
            'client_country_code': 'EN', 'fb_api_caller_class': 'com.facebook.registration.protocol.RegisterAccountMethod', 
            'fb_api_req_friendly_name': 'registerAccount', 'firstname': first_name, 'format': 'json', 
            'gender': gender, 'lastname': last_name, 'email': email, 'locale': 'en_US', 'method': 'user.register', 
            'password': password, 'reg_instance': self._generate_random_string(32), 'return_multiple_errors': True
        }
        sorted_req = sorted(req.items(), key=lambda x: x[0])
        sig = ''.join(f'{k}={v}' for k, v in sorted_req)
        ensig = hashlib.md5((sig + self.secret).encode()).hexdigest()
        req['sig'] = ensig

        print("[+] Sending registration request to Facebook API...")
        reg = self._api_call(self.facebook_api_url, req)

        if reg and reg.get('new_user_id') and 'session_info' in reg and 'access_token' in reg['session_info']:
            id_val = reg['new_user_id']
            token = reg['session_info']['access_token']

            self.current_user_data = UserData(email, password, first_name, last_name, birthday, id_val, token)
            print(f'\n***** [SUCCESS] Account Registered! ID: {id_val} *****')

            # Save username
            try:
                with open('username.txt', 'a') as f:
                    f.write(f"{email}\n")
                print(f"[✓] Email saved to username.txt")
            except IOError as e:
                print(f"[!] Error saving to username.txt: {e}")
        else:
            print(f"[×] Facebook Registration Failed. Response: {json.dumps(reg, indent=2)}")
            self.current_user_data = None

        print("--------------------------------------------------")

    # =========================================================
    # 4. DASHBOARD ACTIONS (The Menu System)
    # =========================================================

    def action_manual_input(self):
        """Mode 1: Create FB Account (Manual Mail Input)."""
        print("\n--- MODE 1: MANUAL FB CREATION ---")
        try:
            email = input("Enter Email: ")
            password = input("Enter Password: ")
            first_name = input("Enter First Name: ")
            last_name = input("Enter Last Name: ")
            # Simple date input for demonstration
            bday_str = input("Enter Birthday (YYYY-MM-DD): ")
            birthday = time.strptime(bday_str, '%Y-%m-%d') 

            # We use the registration logic, bypassing Mail.tm setup
            self._register_facebook_account(email, password, first_name, last_name, birthday)

        except ValueError:
            print("[!] Date format error. Please use YYYY-MM-DD.")
        except Exception as e:
            print(f"[!] Error during manual setup: {e}")


    def action_auto_mailtm(self):
        """Mode 2: Create FB Account (Auto using Mail.tm)."""
        print("\n--- MODE 2: AUTO MAIL.TM CREATION ---")

        # Step 1: Ensure domains are loaded (Lazy Loading)
        if not self.mail_tm_domains:
            self.mail_tm_client.fetch_domains()
            self.mail_tm_domains = self.mail_tm_client.domains

        if not self.mail_tm_domains:
            print("[!] CRITICAL: Cannot use Mail.tm. Try another provider or check API.")
            return

        # Step 2: Create Email
        credentials = self.mail_tm_client.create_account()

        if credentials:
            email, password, first_name, last_name, birthday = credentials
            # Step 3: Register
            self._register_facebook_account(email, password, first_name, last_name, birthday)
        else:
            print("[!] Automatic creation failed. Try another provider if implemented.")

    def action_logout(self):
        """Mode 3: Logout - Resets the application state."""
        print("\n--- LOGOUT SEQUENCE INITIATED ---")
        self.current_user_data = None
        self.active_provider_name = None
        print("[✓] State reset. Application is IDLE.")


    # =========================================================
    # 5. MAIN DASHBOARD LOOP
    # =========================================================

    def run(self):
        """Main loop controlling the dashboard interface."""
        while True:
            self._print_banner()
            print("Select an operation:")
            print("  [1] Create FB Account (Manual Mail Input)")
            print("  [2] Create FB Account (Auto Mail.tm)")
            print("  [3] Logout / Reset State")
            print("  [Q] Quit Program")

            choice = input("\n>>> Enter choice (1/2/3/Q): ").strip().upper()

            if choice == '1':
                self.action_manual_input()
            elif choice == '2':
                self.action_auto_mailtm()
            elif choice == '3':
                self.action_logout()
            elif choice == 'Q':
                print("\n[INFO] Exiting Dashboard. Goodbye!")
                break
            else:
                print("[!] Invalid selection. Please choose from the menu.")

            time.sleep(1) # Pause to let the user absorb the result

if __name__ == "__main__":
    # --- Configuration Values ---
    KEY = '882a8490361da98702bf97a021ddc14d'
    SEC = '62f8ce9f74b12f84c123cc23437a4a32'
    # ----------------------------

    generator = AccountGenerator(api_key=KEY, secret=SEC)
    generator.run()
