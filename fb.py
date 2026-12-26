import requests
import random
import string
import json
import hashlib
from faker import Faker
import time # Added for potential delays

# --- Configuration ---
API_KEY = '882a8490361da98702bf97a021ddc14d'
SECRET = '62f8ce9f74b12f84c123cc23437a4a32'
FACEBOOK_API_URL = 'https://b-api.facebook.com/method/user.register'
MAIL_TM_URL = "https://api.mail.tm/domains"
USERNAME_FILE = 'username.txt'
# ---------------------

def print_banner():
    """Prints the startup banner."""
    print(f"""
┏━━━━━━━━━━━━━━━━━━━━━━━━━━┓
› By :- @darnketarmy
┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛ """)
    print('\x1b[38;5;208m⇼'*60)
    print('\x1b[38;5;22m•'*60)
    print('\x1b[38;5;22m•'*60)
    print('\x1b[38;5;208m⇼'*60)

def generate_random_string(length):
    """Generates a random string of specified length."""
    letters_and_digits = string.ascii_letters + string.digits
    return ''.join(random.choice(letters_and_digits) for _ in range(length))

def get_mail_domains():
    """Fetches list of available email domains from Mail.tm API."""
    try:
        response = requests.get(MAIL_TM_URL, timeout=10)
        response.raise_for_status() # Raises an HTTPError for bad responses (4xx or 5xx)
        data = response.json()
        return data.get('hydra:member')
    except requests.exceptions.RequestException as e:
        print(f'[×] Mail.tm API Error: Could not fetch domains. Error: {e}')
        return None

def create_mail_tm_account():
    """Creates a new account on Mail.tm and returns credentials."""
    print("\n[+] Fetching Mail.tm domains...")
    mail_domains = get_mail_domains()
    if not mail_domains:
        print("[!] Could not retrieve mail domains. Aborting account creation.")
        return None, None, None, None, None

    print("[+] Creating new Mail.tm account...")
    try:
        # Select random domain and generate user info
        domain = random.choice(mail_domains)['domain']
        username = generate_random_string(10)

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

        print(f'[✓] Account created successfully: {username}@{domain}')
        return f"{username}@{domain}", password, first_name, last_name, birthday

    except requests.exceptions.RequestException as e:
        print(f'[×] Email Service Error: Failed to create Mail.tm account. Error: {e}')
        return None, None, None, None, None
    except Exception as e:
        print(f'[×] General Error during account creation: {e}')
        return None, None, None, None, None


def _call(url, params, post=True):
    """Helper function to call APIs."""
    headers = {
        'User-Agent': '[FBAN/FB4A;FBAV/35.0.0.48.273;FBDM/{density=1.33125,width=800,height=1205};FBLC/en_US;FBCR/;FBPN/com.facebook.katana;FBDV/Nexus 7;FBSV/4.1.1;FBBK/0;]'
    }
    try:
        if post:
            response = requests.post(url, data=params, headers=headers, timeout=15)
        else:
            response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"[!!] API Call Error: Could not reach {url}. Error: {e}")
        return None


def register_facebook_account(email, password, first_name, last_name, birthday):
    """Registers the generated email/credentials on Facebook."""
    print("\n==================================================")
    print(">>> Starting Facebook Registration Process <<<")

    gender = random.choice(['M', 'F'])

    # Request payload construction
    req = {
        'api_key': API_KEY,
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
        'reg_instance': generate_random_string(32),
        'return_multiple_errors': True
    }

    # Signature generation
    sorted_req = sorted(req.items(), key=lambda x: x[0])
    sig = ''.join(f'{k}={v}' for k, v in sorted_req)
    ensig = hashlib.md5((sig + SECRET).encode()).hexdigest()
    req['sig'] = ensig

    print("[+] Sending registration request to Facebook API...")
    reg = _call(FACEBOOK_API_URL, req)

    if reg and 'new_user_id' in reg and 'session_info' in reg and 'access_token' in reg['session_info']:
        id_val = reg['new_user_id']
        token = reg['session_info']['access_token']

        # Success output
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

        # Save username (assuming you want to save the email or username)
        try:
            with open(USERNAME_FILE, 'a') as f:
                f.write(f"{email}\n")
            print(f"[✓] Email saved to {USERNAME_FILE}")
        except IOError as e:
            print(f"[!] Error saving to {USERNAME_FILE}: {e}")
    elif reg:
        print(f"[×] Facebook API responded with errors: {json.dumps(reg, indent=2)}")
    else:
        print("[×] Facebook Registration Failed: No response received or invalid data.")

    print("==================================================")


# --- Main Execution ---
if __name__ == "__main__":
    print_banner()

    try:
        count_input = input('[+] How Many Accounts You Want to Generate: ')
        if not count_input.isdigit():
            print("[!] Invalid input. Exiting.")
        else:
            num_accounts = int(count_input)

            for i in range(1, num_accounts + 1):
                print(f"\n{'='*5} Starting Account Generation #{i} of {num_accounts} {'='*5}")

                # 1. Get credentials
                email, password, first_name, last_name, birthday = create_mail_tm_account()

                if email and password and first_name and last_name and birthday:
                    # 2. Register on Facebook
                    register_facebook_account(email, password, first_name, last_name, birthday)
                else:
                    print(f"\n[!] Skipping registration for Account #{i} due to missing credentials.")

                print('\x1b[38;5;208m⇼'*60)
                time.sleep(2) # Small delay between accounts for rate limiting

    except KeyboardInterrupt:
        print("\n[!] Process interrupted by user (Ctrl+C). Exiting.")
    except Exception as e:
        print(f"\n[CRITICAL ERROR] An unexpected error occurred in the main loop: {e}")
