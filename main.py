import os
import sys
import json
import time
import hashlib
from datetime import datetime

# UI Libraries
try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
except ImportError:
    print("Please install colorama: pip install colorama")
    sys.exit()

# Password Masking Library
try:
    import pwinput
except ImportError:
    print(f"{Fore.RED}❌ Missing library: pwinput")
    print(f"{Fore.YELLOW}Please run: pip install pwinput")
    sys.exit()

# Import Your Modules
try:
    import products
    import news
    import movie
    import forums
    import manual
    import social_media
except ImportError as e:
    print(f"{Fore.RED}❌ CRITICAL ERROR: Missing module. {e}")
    print(f"{Fore.YELLOW}Ensure all modules are in this folder.")
    sys.exit()

# Configuration
USER_DB_FILE = "users_secure.json"
APP_VERSION = "1.0 Professional"
CREDITS = "Bilal Jamil & Hamna Rizwan"

# Global state
users = {}
current_user = None

def load_users():
    """Load users from database"""
    global users
    if not os.path.exists(USER_DB_FILE):
        return {}
    try:
        with open(USER_DB_FILE, 'r') as f:
            users = json.load(f)
            return users
    except:
        return {}

def save_users():
    """Save users to database"""
    global users
    with open(USER_DB_FILE, 'w') as f:
        json.dump(users, f, indent=4)

def hash_password(password):
    """Hash password with SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def print_header(text):
    """Print styled header"""
    os.system('cls' if os.name == 'nt' else 'clear')
    print(f"{Fore.BLUE}╔{'═'*58}╗")
    print(f"{Fore.BLUE}║ {Fore.WHITE}{text.center(56)}{Fore.BLUE} ║")
    print(f"{Fore.BLUE}╚{'═'*58}╝\n")

def login():
    """Handle user login"""
    global users, current_user
    
    print_header("SECURE LOGIN")
    
    while True:
        username = input(f"{Fore.CYAN}   👤 Username: {Style.RESET_ALL}").strip()
        if not username:
            print(f"{Fore.RED}   ⚠️  Username cannot be empty.")
            continue
        break
        
    password = pwinput.pwinput(prompt=f"{Fore.CYAN}   🔐 Password: {Style.RESET_ALL}", mask='*').strip()
    
    if not password:
        print(f"\n{Fore.RED}   ❌ Password cannot be empty.")
        time.sleep(1)
        return False
    
    if username in users:
        if users[username]['password'] == hash_password(password):
            current_user = username
            print(f"\n{Fore.GREEN}   ✅ Access Granted. Welcome back, {users[username]['name']}!")
            time.sleep(1)
            return True
    
    print(f"\n{Fore.RED}   ❌ Invalid credentials.")
    time.sleep(1)
    return False

def signup():
    """Handle user registration"""
    global users, current_user
    
    print_header("NEW USER REGISTRATION")
    
    # Get Name
    while True:
        name = input(f"{Fore.CYAN}   👤 Full Name: {Style.RESET_ALL}").strip()
        if len(name) < 2:
            print(f"{Fore.RED}   ⚠️  Name must be at least 2 characters.")
        else:
            break

    # Get Username
    while True:
        username = input(f"{Fore.CYAN}   👤 Choose Username: {Style.RESET_ALL}").strip()
        if len(username) < 3:
            print(f"{Fore.RED}   ⚠️  Username must be at least 3 characters.")
        elif username in users:
            print(f"{Fore.RED}   ⚠️  Username already exists. Try another.")
        else:
            break
    
    # Get Password
    while True:
        password = pwinput.pwinput(prompt=f"{Fore.CYAN}   🔐 Choose Password: {Style.RESET_ALL}", mask='*').strip()
        if len(password) < 4:
            print(f"{Fore.RED}   ⚠️  Password too short (min 4 chars).")
            continue
            
        confirm = pwinput.pwinput(prompt=f"{Fore.CYAN}   🔐 Confirm Password: {Style.RESET_ALL}", mask='*').strip()

        if password != confirm:
            print(f"{Fore.RED}   ❌ Passwords do not match. Try again.")
        else:
            break

    # Save User
    users[username] = {
        'name': name,
        'password': hash_password(password),
        'joined': datetime.now().strftime("%Y-%m-%d")
    }
    save_users()
    print(f"\n{Fore.GREEN}   ✅ Account created successfully! Please login.")
    time.sleep(1.5)
    return True

def print_banner():
        os.system('cls' if os.name == 'nt' else 'clear')
        banner = f"""
{Fore.CYAN}   ███████╗███████╗███╗   ██╗████████╗██╗███╗   ███╗███████╗███╗   ██╗████████╗
{Fore.CYAN}   ██╔════╝██╔════╝████╗  ██║╚══██╔══╝██║████╗ ████║██╔════╝████╗  ██║╚══██╔══╝
{Fore.CYAN}   ███████╗█████╗  ██╔██╗ ██║   ██║   ██║██╔████╔██║█████╗  ██╔██╗ ██║   ██║   
{Fore.CYAN}   ╚════██║██╔══╝  ██║╚██╗██║   ██║   ██║██║╚██╔╝██║██╔══╝  ██║╚██╗██║   ██║   
{Fore.CYAN}   ███████║███████╗██║ ╚████║   ██║   ██║██║ ╚═╝ ██║███████╗██║ ╚████║   ██║   
{Fore.CYAN}   ╚══════╝╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚═╝╚═╝     ╚═╝╚══════╝╚═╝  ╚═══╝   ╚═╝   
{Fore.YELLOW}                                    3 6 0   A N A L Y T I C S
{Style.RESET_ALL}"""
        print(banner)
        print(f"{Fore.WHITE}{'═'*80}")
        print(f"{Fore.GREEN}   SYSTEM STATUS: {Fore.WHITE}ONLINE   |   {Fore.GREEN}VERSION: {Fore.WHITE}{APP_VERSION}")
        print(f"{Fore.GREEN}   DEVELOPERS:    {Fore.WHITE}{CREDITS}")
        print(f"{Fore.WHITE}{'═'*80}\n")

def loading_animation(text="Processing"):
    """Show loading animation"""
    chars = "/─\|" 
    for i in range(10):
        sys.stdout.write(f'\r{Fore.YELLOW}   ⏳ {text}... {chars[i % len(chars)]}')
        sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write('\r' + ' '*50 + '\r')

def run_products():
    """Run product analysis module"""
    loading_animation("Initializing Product Module")
    print(f"\n{Fore.CYAN}   🛍️  PRODUCT INTELLIGENCE HUB")
    prod_name = input(f"   Enter Product Name to Analyze: ").strip()
    if not prod_name:
        return
    
    results = products.analyze_product(prod_name)
    if results:
        products.print_results(results)
        products.save_search_result(results)
        products.save_detailed_results(results)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def run_news():
    """Run news analysis module"""
    loading_animation("Connecting to News Wires")
    if news.NEWS_API_KEY == "YOUR_NEWS_API_KEY":
        print(f"{Fore.RED}   ⚠️ API Key missing in news.py")
        input("   Press Enter..."); 
        return
    
    print(f"\n{Fore.CYAN}   📰  GLOBAL NEWS ANALYZER")
    topic = input(f"   Enter News Topic: ").strip()
    if not topic:
        return
    
    results = news.analyze_topic(topic)
    if results:
        news.print_results(results)
        news.save_search_result(results)
        news.save_detailed_results(results)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def run_social():
    """Run social media module"""
    loading_animation("Scanning Social Graph")
    print(f"\n{Fore.CYAN}   📱  SOCIAL MEDIA & VIRAL TRENDS")
    print(f"{Fore.WHITE}   Analyze viral people, hashtags, or trending events.")
    query = input(f"   Enter Person/Topic: ").strip()
    if not query:
        return
    
    results = social_media.analyze_viral_topic(query)
    if results:
        social_media.print_social_report(results)
        social_media.save_results(results)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def run_forums():
    """Run forums analysis module"""
    loading_animation("Accessing Discussion Boards")
    print(f"\n{Fore.CYAN}   💬  COMMUNITY DISCUSSION ANALYZER")
    topic = input(f"   Enter Discussion Topic: ").strip()
    if not topic:
        return
    
    results = forums.analyze_topic(topic)
    if results:
        forums.print_results(results)
        forums.save_search_result(results)
        forums.save_detailed_results(results)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def run_movies():
    """Run movie analysis module"""
    loading_animation("Querying TMDB Database")
    if movie.TMDB_API_KEY == "YOUR_TMDB_API_KEY":
        print(f"{Fore.RED}   ⚠️ API Key missing in movie.py")
        input("   Press Enter..."); 
        return

    print(f"\n{Fore.CYAN}   🎬  ENTERTAINMENT ANALYTICS")
    film = input(f"   Enter Movie Name: ").strip()
    if not film:
        return
    
    results = movie.analyze_movie(film)
    if results:
        movie.print_results(results)
        movie.save_search_result(results)
        movie.save_detailed_results(results)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def run_manual():
    """Run manual text analysis module"""
    print(f"\n{Fore.CYAN}   ✍️  MANUAL TEXT ANALYSIS")
    text = input(f"   Enter text to analyze: ").strip()
    if text:
        res = manual.analyze_sentiment(text)
        manual.print_results(res)
    
    input(f"\n{Fore.YELLOW}   Press Enter to return to dashboard...")

def main_menu():
    """Main menu loop"""
    global current_user
    
    while True:
        print_banner()
        print(f"{Fore.CYAN}   Logged in as: {Fore.WHITE}{current_user}\n")
        
        print(f"{Fore.BLUE}   ╔════════════════════════════════════════════════════╗")
        print(f"{Fore.BLUE}   ║ {Fore.YELLOW}SELECT ANALYSIS MODULE:{Fore.BLUE}                        ║")
        print(f"{Fore.BLUE}   ╠════════════════════════════════════════════════════╣")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[1] 🛍️  Product Intelligence (Real Data)       {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[2] 📰  Global News & Media Analysis           {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[3] 📱  Social Media & Viral Trends            {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[4] 💬  Forums & Community Health              {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[5] 🎬  Movie & Entertainment Analytics        {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[6] ✍️  Manual / Quick Text Analysis           {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ║ {Fore.WHITE}[0] 🚪  Logout                                 {Fore.BLUE}║")
        print(f"{Fore.BLUE}   ╚════════════════════════════════════════════════════╝\n")
        
        choice = input(f"{Fore.GREEN}   👉 Enter selection: {Style.RESET_ALL}")

        if choice == '1':
            run_products()
        elif choice == '2':
            run_news()
        elif choice == '3':
            run_social()
        elif choice == '4':
            run_forums()
        elif choice == '5':
            run_movies()
        elif choice == '6':
            run_manual()
        elif choice == '0':
            print(f"\n{Fore.YELLOW}   👋 Logging out...")
            time.sleep(1)
            current_user = None
            return
        else:
            print(f"{Fore.RED}   ❌ Invalid selection.")
            time.sleep(1)

def start():
    """Start authentication and main app"""
    global users, current_user
    
    users = load_users()
    
    while True:
        print_header(f"SENTIMENT 360 - v{APP_VERSION}")
        print(f"{Fore.WHITE}   Welcome to SENTIMENT 360 - the ultimate sentiment analysis suite.")
        print(f"{Fore.WHITE}   Powered by {Fore.CYAN}Hybrid Lexicons & Real-time Data Gathering{Fore.WHITE}.\n")
        
        print(f"   [1] {Fore.GREEN}Login")
        print(f"   [2] {Fore.YELLOW}Sign Up")
        print(f"   [3] {Fore.RED}Exit")
        
        choice = input(f"\n{Fore.CYAN}   👉 Select option: {Style.RESET_ALL}")
        
        if choice == '1':
            if login():
                main_menu()
        elif choice == '2':
            signup()
        elif choice == '3':
            print(f"\n{Fore.CYAN}   Thank you for using Sentiment 360.")
            sys.exit()

if __name__ == "__main__":
    start()
