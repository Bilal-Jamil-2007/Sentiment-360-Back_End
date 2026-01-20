import requests
import feedparser
from GoogleNews import GoogleNews
from pytrends.request import TrendReq
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
import nltk
from datetime import datetime
import os
import csv
import time
from collections import Counter
from colorama import Fore, Back, Style, init
import urllib.parse  # <--- ADDED THIS TO FIX URL ERRORS

# Initialize Colorama for Windows compatibility
init(autoreset=True)

# Initialize NLTK resources safely
try:
    nltk.data.find('sentiment/vader_lexicon.zip')
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    print("Downloading necessary NLTK data...")
    nltk.download('vader_lexicon', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)

sia = SentimentIntensityAnalyzer()

# Global session with headers
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
})

# File configurations
RESULTS_DIR = "social_media_results"
TRENDS_CSV = os.path.join(RESULTS_DIR, "viral_trends.csv")

def create_directories():
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

def get_sentiment(text):
    """Calculate sentiment scores"""
    scores = sia.polarity_scores(text)
    return {
        'compound': scores['compound'],
        'score': round(((scores['compound'] + 1) / 2) * 10, 1),
        'status': 'Positive' if scores['compound'] > 0.05 else 'Negative' if scores['compound'] < -0.05 else 'Neutral'
    }

def search_google_trends(query):
    """Get trending data from Google Trends (No API Key Required)"""
    print(f"   📡 Fetching Google Trends data...")
    trend_data = {}
    
    try:
        # Initialize
        pytrends = TrendReq(hl='en-US', tz=360)
        time.sleep(2)  # Wait to avoid rate limits
        
        # Interest over time
        pytrends.build_payload([query], timeframe='today 1m')
        interest_df = pytrends.interest_over_time()
        
        if not interest_df.empty:
            trend_data['current_interest'] = int(interest_df[query].iloc[-1])
            trend_data['peak_interest'] = int(interest_df[query].max())
            trend_data['avg_interest'] = int(interest_df[query].mean())
        
        # Related queries
        time.sleep(1)
        try:
            related_queries = pytrends.related_queries()
            if related_queries and related_queries[query]['rising'] is not None:
                trend_data['rising_queries'] = related_queries[query]['rising'].head(3)['query'].tolist()
        except:
            pass
        
        return trend_data
    
    except Exception as e:
        # Catch 400/429 errors gracefully so the script doesn't crash
        print(f"   ⚠️ Google Trends Error: {str(e)[:50]} (Skipping Trends)")
        return {}

def search_reddit_rss(query):
    """Get Reddit data via RSS (No API Key Required)"""
    print(f"   📡 Scanning Reddit Feeds (RSS)...")
    posts = []
    
    # FIX: URL Encode the query (Changes 'IMRAN KHAN' to 'IMRAN+KHAN')
    encoded_query = urllib.parse.quote_plus(query)
    rss_url = f"https://www.reddit.com/search.rss?q={encoded_query}&sort=relevance&t=month"
    
    try:
        response = session.get(rss_url, timeout=10)
        if response.status_code == 200:
            feed = feedparser.parse(response.content)
            for entry in feed.entries[:15]:
                posts.append({
                    'source': 'Reddit',
                    'content': entry.title,
                    'url': entry.link,
                    'author': entry.get('author', 'Reddit User'),
                    'timestamp': entry.get('updated', '')
                })
    except Exception as e:
        print(f"   ⚠️ Reddit Error: {e}")
            
    return posts

def search_news_rss(query):
    """Fallback: Get news from BBC RSS feed"""
    print(f"   📡 Using RSS News Feeds (Fallback)...")
    posts = []
    
    bbc_url = f"http://feeds.bbc.co.uk/news/rss.xml"
    
    try:
        feed = feedparser.parse(bbc_url)
        for entry in feed.entries[:10]:
            if query.lower() in entry.title.lower() or query.lower() in entry.get('summary', '').lower():
                posts.append({
                    'source': 'BBC News',
                    'content': entry.title,
                    'url': entry.link,
                    'author': 'BBC',
                    'timestamp': entry.get('published', '')
                })
        
        if not posts:
            print(f"   ℹ️ No exact matches in BBC Top Stories.")
            
    except Exception as e:
        print(f"   ⚠️ RSS News Error: {e}")
    
    return posts

def search_google_news(query):
    """Get News via GoogleNews Lib"""
    print(f"   📡 Aggregating Google News...")
    posts = []
    
    try:
        googlenews = GoogleNews(lang='en', period='7d')
        googlenews.search(query)
        results = googlenews.result()
        
        if not results:
            print(f"   ℹ️ No Google News results. Trying alternative RSS approach...")
            return search_news_rss(query)
        
        for item in results[:15]:
            posts.append({
                'source': item.get('media', 'Google News'),
                'content': item.get('title', ''),
                'url': item.get('link', ''),
                'author': item.get('site', 'News Outlet'),
                'timestamp': item.get('date', '')
            })
    except Exception as e:
        print(f"   ⚠️ Google News Error: {str(e)[:50]}. Using RSS fallback...")
        posts = search_news_rss(query)
            
    return posts

def extract_keywords(text):
    """Extract keywords from text"""
    try:
        tokens = word_tokenize(text.lower())
        stop_words = set(stopwords.words('english'))
        stop_words.update(['reddit', 'comments', 'submitted', 'https', 'href', 'posted', 'news'])
        
        keywords = [w for w in tokens if w.isalnum() and w not in stop_words and len(w) > 3]
        return keywords
    except:
        return []

def analyze_viral_topic(query):
    """Analyze a topic using keyless sources"""
    print(f"\n   🔍 SEARCHING VIRAL SOURCES FOR: '{query}'")
    
    # 1. Fetch Data
    trend_data = search_google_trends(query)
    social_posts = search_reddit_rss(query)
    news_posts = search_google_news(query)
    
    all_posts = social_posts + news_posts
    
    if not all_posts:
        return None

    print(f"   ⚡ Analyzing {len(all_posts)} interactions...")
    
    # 2. Analyze Sentiment
    analyzed_data = []
    total_score = 0
    text_corpus = ""
    
    for p in all_posts:
        analysis = get_sentiment(p['content'])
        p.update(analysis)
        analyzed_data.append(p)
        total_score += analysis['score']
        text_corpus += " " + p['content']
            
    # 3. Extract Trends/Keywords
    keywords = extract_keywords(text_corpus)
    top_keywords = Counter(keywords).most_common(5)
    
    # 4. Calculate Virality
    social_count = len(social_posts)
    news_count = len(news_posts)
    
    if len(all_posts) > 0:
        avg_score = round(total_score / len(all_posts), 1)
    else:
        avg_score = 5.0
    
    base_virality = (len(all_posts) / 30) * 100
    
    if trend_data and 'current_interest' in trend_data:
        google_boost = (trend_data['current_interest'] / 100) * 30 
        base_virality += google_boost
    
    virality_score = min(100, int(base_virality))
    
    if virality_score > 80: level = "GLOBAL PHENOMENON 🌍"
    elif virality_score > 60: level = "VIRAL TREND 🚀"
    elif virality_score > 40: level = "GROWING BUZZ 📈"
    else: level = "NICHE TOPIC 🎯"

    return {
        'query': query,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'stats': {'social': social_count, 'news': news_count},
        'virality': {'score': virality_score, 'level': level},
        'sentiment': {
            'score': avg_score,
            'verdict': "Supportive" if avg_score > 6 else "Critical" if avg_score < 4 else "Mixed"
        },
        'google_trends': trend_data,
        'keywords': top_keywords,
        'posts': analyzed_data
    }

def print_social_report(data):
    """Print Report"""
    if not data:
        print("❌ No data found.")
        return

    s_score = data['sentiment']['score']
    s_color = Fore.GREEN if s_score > 6 else Fore.RED if s_score < 4 else Fore.YELLOW
    v_score = data['virality']['score']
    v_color = Fore.MAGENTA if v_score > 70 else Fore.CYAN

    print("\n" + f"{Fore.MAGENTA}╔{'═'*78}╗")
    print(f"{Fore.MAGENTA}║ {Fore.WHITE}{'📱 SOCIAL MEDIA & VIRAL TRENDS'.center(76)} {Fore.MAGENTA}║")
    print(f"{Fore.MAGENTA}╚{'═'*78}╝")

    print(f"\n{Fore.MAGENTA} ▶ TREND METRICS: {Fore.WHITE}{data['query'].upper()}")
    print(f"   {Fore.WHITE}Virality Score:    {v_color}{'█' * (v_score // 10)}{Fore.BLACK}{'█' * (10 - (v_score // 10))} {v_score}/100")
    print(f"   {Fore.WHITE}Status:            {v_color}{data['virality']['level']}")
    print(f"   {Fore.WHITE}Volume:            {Fore.CYAN}{data['stats']['social']} Social Threads {Fore.WHITE}| {Fore.BLUE}{data['stats']['news']} News Articles")

    if data['google_trends']:
        print(f"\n{Fore.MAGENTA} ▶ GOOGLE TRENDS DATA")
        trends = data['google_trends']
        if 'current_interest' in trends:
            print(f"   {Fore.WHITE}Current Interest: {Fore.YELLOW}{trends['current_interest']}/100")
            print(f"   {Fore.WHITE}Peak Interest:    {Fore.YELLOW}{trends['peak_interest']}/100")
            print(f"   {Fore.WHITE}Avg Interest:     {Fore.YELLOW}{trends['avg_interest']}/100")
        if 'rising_queries' in trends:
            print(f"   {Fore.WHITE}Rising Searches:  {Fore.CYAN}{', '.join(trends['rising_queries'])}")

    print(f"\n{Fore.MAGENTA} ▶ PUBLIC PERCEPTION")
    print(f"   {Fore.WHITE}Sentiment:        {s_color}{s_score}/10 ({data['sentiment']['verdict']})")
    
    print(f"\n{Fore.MAGENTA} ▶ WHAT PEOPLE ARE SAYING")
    print(f"   {Fore.BLACK}{Back.WHITE} KEYWORD           FREQ {Style.RESET_ALL}")
    for word, count in data['keywords']:
        print(f"   {Fore.WHITE}{word:<16} {Fore.YELLOW}{count}")

    print(f"\n{Fore.MAGENTA} ▶ TOP VIRAL SOURCES")
    for i, post in enumerate(data['posts'][:5], 1):
        src_col = Fore.RED if post['source'] == 'Reddit' else Fore.BLUE
        sent_icon = "👍" if post['status'] == 'Positive' else "👎" if post['status'] == 'Negative' else "🤷"
        content_clean = post['content'][:75].replace('\n', ' ')
        print(f"   {Fore.WHITE}{i}. {src_col}[{post['source']}] {Fore.WHITE}{content_clean}...")
        print(f"      {sent_icon} {post['status']} {Fore.BLACK}| {post['author']}")

    print(f"\n{Fore.MAGENTA}{'═'*80}{Style.RESET_ALL}\n")

def save_results(data):
    """Save to CSV"""
    if not data: return
    
    file_exists = os.path.isfile(TRENDS_CSV)
    with open(TRENDS_CSV, 'a', newline='', encoding='utf-8') as f:
        headers = ['Timestamp', 'Query', 'Virality', 'Sentiment', 'Social_Vol', 'News_Vol', 'Google_Interest']
        writer = csv.DictWriter(f, fieldnames=headers)
        if not file_exists: writer.writeheader()
        
        google_interest = data['google_trends'].get('current_interest', 0) if data['google_trends'] else 0
        
        writer.writerow({
            'Timestamp': data['timestamp'],
            'Query': data['query'],
            'Virality': data['virality']['score'],
            'Sentiment': data['sentiment']['score'],
            'Social_Vol': data['stats']['social'],
            'News_Vol': data['stats']['news'],
            'Google_Interest': google_interest
        })
    
    print(f"✅ Results saved to {TRENDS_CSV}")

if __name__ == "__main__":
    create_directories()
    q = input("Enter viral topic: ")
    res = analyze_viral_topic(q)
    if res:
        print_social_report(res)
        save_results(res)
    print()
