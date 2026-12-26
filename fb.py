import requests
import random
import string
import json
import hashlib
from faker import Faker
import time

class AccountGenerator:
    """
    A class to handle the entire workflow of generating Mail.tm accounts
    and registering them on Facebook.
    """
    def __init__(self, api_key, secret):
        # --- Configuration ---
        self.api_key = api_key
        self.secret = secret
        self.facebook_api_url = 'https://b-api.facebook.com/method/user.register'
        self.mail_tm_url = "https://api.mail.tm/domains"
        self.username_file = 'username.txt'
        self.fb_user_agent = '[FBAN/FB4A;FBAV/35.0.0.48.273;FBDM/{density=1.33125,width=800,height=1205};FBLC/en_US;FBCR/;FBPN/com.facebook.katana;FBDV/Nexus 7;FBSV/4.1.1;FBBK/0;]'

        self.fake = Faker()
        self.domains = None

    def _print_banner(self):
        """Prints the startup banner."""
        print(f"""
┏━━━━━━━━━━━━━━━━━━━━━━━━━━┓
› By :- @darnketarmy
┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛ """)
        print('\x1b[38;5;208m⇼'*60)
        print('\x1b[38;5;22m•'*60)
        print('\x1b[38;5;22m•'*60)
        print('\x1b[38;5;208m⇼'*60)

    def _generate_random_string(self, length):
        """Generates a random string of specified length."""
        letters_and_digits = string.ascii_letters + string.digits
        return ''.join(random.choice(letters_and_digits) for _ in range(length))

    def _get_mail_domains(self):
        """Fetches list of available email domains from Mail.tm API."""
        print("\n[+] Fetching Mail.tm domains...")
        try:
            response = requests.get(self.mail_tm_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.domains = data.get('hydra:member')
            print(f'[✓] Successfully fetched {len(self.domains)} domains.')
        except requests.exceptions.RequestException as e:
            print(f'[×] Mail.tm API Error: Could not fetch domains. Error: {e}')
            self.domains = None
        return self.domains

    def _api_call(self, url, params, post=True):
        """Helper function to call APIs with standardized headers and timeouts."""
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

    def _create_mail_tm_account(self):
        """Creates a new account on Mail.tm and returns credentials."""
        if not self.domains:
            print("[!] Cannot create account: Domain list is empty.")
            return None

        print("[+] Creating new Mail.tm account...")
        try:
            domain = random.choice(self.domains)['domain']
            username = self._generate_random_string(10)

            password = self.fake.password()
            birthday = self.fake.date_of_birth(minimum_age=18, maximum_age=45)
            first_name = self.fake.first_name()
            last_name = self.fake.last_name()

            url = "https://api.mail.tm/accounts"
            headers = {"Content-Type": "application/json"}
            data = {"address": f"{username}@{domain}", "password": password}

            response = requests.post(url, headers=headers, json=data, timeout=15)
            response.raise_for_status()

            print(f'[✓] Mail.tm Account Created: {username}@{domain}')
            return f"{username}@{domain}", password, first_name, last_name, birthday

        except requests.exceptions.RequestException as e:
            print(f'[×] Email Service Error: Failed to create Mail.tm account. Error: {e}')
            return None
        except Exception as e:
            print(f'[×] General Error during account creation: {e}')
            return None

    def _register_facebook_account(self, email, password, first_name, last_name, birthday):
        """Registers the generated email/credentials on Facebook."""
        print("\n==================================================")
        print("&gt;&gt;&gt; Starting Facebook Registration Process &lt;&lt;&lt;")

        gender = random.choice(['M', 'F'])

        # Request payload construction
        req = {
            'api_key': self.api_key,
            'attempt_login': True,
            'birthday': birthday.strftime('%Y-%m-%d'),
            'client_country_code': 'EN',
            'fb_api_caller_class': 'com.facebook.registration.protocol.RegisterAccountMethod',
            'fb_api_req_friendly_name': 'registerAccount',
            'firstname': first_name,
            'format': 'json',
            'gender': gender,
            'lastname': last_name,
            'email': email,
            'locale': 'en_US',
            'method': 'user.register',
            'password': password,
            'reg_instance': self._generate_random_string(32),
            'return_multiple_errors': True
        }

        # Signature generation
        sorted_req = sorted(req.items(), key=lambda x: x[0])
        sig = ''.join(f'{k}={v}' for k, v in sorted_req)
        ensig = hashlib.md5((sig + self.secret).encode()).hexdigest()
        req['sig'] = ensig

        print("[+] Sending registration request to Facebook API...")
        reg = self._api_call(self.facebook_api_url, req)

        if reg and reg.get('new_user_id') and 'session_info' in reg and 'access_token' in reg['session_info']:
            id_val = reg['new_user_id']
            token = reg['session_info']['access_token']

            print(f'''
\x1b[38;5;22m⋘▬▭▬▭▬▭▬﴾𓆩OK𓆪﴿▬▭▬▭▬▭▬⋙
✅ SUCCESS! Account Registered.
  EMAIL : {email}
  ID    : {id_val}
  NAME  : {first_name} {last_name}
  BIRTHDAY : {birthday}
  GENDER: {gender}
  TOKEN : {token[:30]}...
⋘▬▭▬▭▬▭▬﴾𓆩OK𓆪﴿▬▭▬▭▬▭▬⋙''')

            # Save username
            try:
                with open(self.username_file, 'a') as f:
                    f.write(f"{email}\n")
                print(f"[✓] Email saved to {self.username_file}")
            except IOError as e:
                print(f"[!] Error saving to {self.username_file}: {e}")
        elif reg:
            print(f"[×] Facebook API responded with errors: {json.dumps(reg, indent=2)}")
        else:
            print("[×] Facebook Registration Failed: No response received or data missing.")

    def run(self):
        """Main execution loop for the generator."""
        self._print_banner()

        # 1. Pre-fetch domains
        self._get_mail_domains()

        # 2. Get user input
        try:
            count_input = input('[+] How Many Accounts You Want to Generate: ')
            if not count_input.isdigit():
                print("[!] Invalid input. Exiting.")
                return
            num_accounts = int(count_input)
        except Exception:
            print("[!] Error reading input. Exiting.")
            return

        # 3. Process accounts
        for i in range(1, num_accounts + 1):
            print(f"\n{'='*5} Starting Account Generation #{i} of {num_accounts} {'='*5}")

            # Create
            credentials = self._create_mail_tm_account()

            if credentials:
                # Register
                self._register_facebook_account(*credentials)
            else:
                print(f"\n[!] Skipping registration for Account #{i} due to failed Mail.tm creation.")

            print('\x1b[38;5;208m⇼'*60)
            time.sleep(2) # Rate limiting buffer

if __name__ == "__main__":
    # --- Configuration Values ---
    # These are the values that were causing the syntax error previously
    KEY = '882a8490361da98702bf97a021ddc14d'
    SEC = '62f8ce9f74b12f84c123cc23437a4a32'
    # ----------------------------

    generator = AccountGenerator(api_key=KEY, secret=SEC)
    generator.run()
