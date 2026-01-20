import requests
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from datetime import datetime
import json
import csv
import os
from collections import Counter
import re

sia = SentimentIntensityAnalyzer()

# Hacker News API Configuration
HN_API_BASE = "https://hacker-news.firebaseio.com/v0"

# File configurations
RESULTS_DIR = "forums_analysis_results"
SEARCH_CSV = os.path.join(RESULTS_DIR, "forum_searches.csv")
COMPARISON_CSV = os.path.join(RESULTS_DIR, "forum_comparisons.csv")
DETAILED_JSON = os.path.join(RESULTS_DIR, "detailed_forum_results.json")

# Category keywords
CATEGORIES = {
    'economic': ['economy', 'inflation', 'gdp', 'market', 'recession', 'currency', 'trade', 'commerce'],
    'financial': ['stock', 'crypto', 'bitcoin', 'investment', 'funds', 'portfolio', 'dividend', 'shares', 'earnings'],
    'social': ['community', 'people', 'society', 'culture', 'lifestyle', 'family', 'health', 'education'],
    'political': ['government', 'politics', 'election', 'policy', 'vote', 'congress', 'senator', 'president', 'law'],
    'tech': ['technology', 'software', 'hardware', 'ai', 'innovation', 'startup', 'app', 'digital', 'tech', 'code'],
    'sports': ['game', 'team', 'player', 'sport', 'match', 'championship', 'score', 'league', 'coach']
}

# Global session
session = requests.Session()

def create_directories():
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

def search_hacker_news(topic, limit=30):
    """Search Hacker News - NO API KEY REQUIRED"""
    try:
        print(f"🔍 Searching Hacker News for '{topic}'...")
        
        response = session.get(f"{HN_API_BASE}/topstories.json")
        story_ids = response.json()[:100]
        
        discussions = []
        for story_id in story_ids:
            if len(discussions) >= limit:
                break
            
            try:
                story_response = session.get(f"{HN_API_BASE}/item/{story_id}.json")
                story = story_response.json()
                
                title = story.get('title', '').lower()
                if topic.lower() in title:
                    discussions.append({
                        'title': story.get('title', ''),
                        'text': story.get('text', ''),
                        'score': story.get('score', 0),
                        'comments': story.get('descendants', 0),
                        'created_time': story.get('time', 0),
                        'url': story.get('url', '')
                    })
            except:
                continue
        
        if not discussions:
            for story_id in story_ids[:limit]:
                try:
                    story_response = session.get(f"{HN_API_BASE}/item/{story_id}.json")
                    story = story_response.json()
                    discussions.append({
                        'title': story.get('title', ''),
                        'text': story.get('text', ''),
                        'score': story.get('score', 0),
                        'comments': story.get('descendants', 0),
                        'created_time': story.get('time', 0),
                        'url': story.get('url', '')
                    })
                except:
                    continue
        
        print(f"✅ Found {len(discussions)} discussions")
        return discussions
    
    except Exception as e:
        print(f"❌ Error searching: {e}")
        return []

def categorize_post(text):
    """Categorize post into categories"""
    text_lower = text.lower()
    scores = {cat: 0 for cat in CATEGORIES.keys()}
    
    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            scores[category] += text_lower.count(keyword)
    
    if max(scores.values()) == 0:
        return 'general'
    
    return max(scores, key=scores.get)

def extract_keywords(text):
    """Extract keywords from text"""
    tokens = word_tokenize(text.lower())
    stop_words = set(stopwords.words('english'))
    keywords = [word for word in tokens if word.isalnum() and word not in stop_words and len(word) > 2]
    return keywords

def analyze_post_sentiment(post):
    """Analyze sentiment of a single post"""
    full_text = f"{post['title']} {post['text']}"
    scores = sia.polarity_scores(full_text)
    sentiment_score = ((scores['compound'] + 1) / 2) * 10
    category = categorize_post(full_text)
    
    return {
        'title': post['title'][:100],
        'sentiment_score': round(sentiment_score, 2),
        'compound': round(scores['compound'], 3),
        'positive': round(scores['pos'], 3),
        'negative': round(scores['neg'], 3),
        'neutral': round(scores['neu'], 3),
        'engagement': post['score'] + (post['comments'] * 2),
        'category': category,
        'upvotes': post['score'],
        'comments': post['comments']
    }

def detect_emerging_trends(posts_data):
    """Detect emerging trends from discussion data"""
    all_keywords = []
    
    for post in posts_data:
        words = extract_keywords(post['title'])
        all_keywords.extend(words)
    
    trending_keywords = Counter(all_keywords).most_common(15)
    trend_strength = "Strong" if len(trending_keywords) > 10 else "Moderate" if len(trending_keywords) > 5 else "Weak"
    
    return {
        'trending_keywords': trending_keywords,
        'trend_strength': trend_strength,
        'unique_topics': len(set(all_keywords))
    }

def assess_community_health(posts_data):
    """Assess overall community health"""
    if not posts_data:
        return {}
    
    avg_sentiment = sum(p['sentiment_score'] for p in posts_data) / len(posts_data)
    positive = len([p for p in posts_data if p['sentiment_score'] > 6])
    negative = len([p for p in posts_data if p['sentiment_score'] < 4])
    neutral = len(posts_data) - positive - negative
    
    avg_engagement = sum(p['engagement'] for p in posts_data) / len(posts_data)
    avg_comments = sum(p['comments'] for p in posts_data) / len(posts_data)
    
    categories = Counter([p['category'] for p in posts_data])
    
    health_score = (
        (avg_sentiment / 10 * 40) +
        ((avg_comments / 100) * 30) +
        ((positive / len(posts_data)) * 20) +
        (len(categories) / 6 * 10)
    )
    health_score = min(100, max(0, health_score))
    
    if health_score > 70:
        health_status = "Excellent"
    elif health_score > 55:
        health_status = "Good"
    elif health_score > 40:
        health_status = "Fair"
    else:
        health_status = "Poor"
    
    return {
        'health_score': round(health_score, 1),
        'health_status': health_status,
        'avg_sentiment': round(avg_sentiment, 2),
        'positive_discussions': positive,
        'negative_discussions': negative,
        'neutral_discussions': neutral,
        'avg_engagement': round(avg_engagement, 2),
        'avg_comments': round(avg_comments, 2),
        'category_distribution': dict(categories.most_common()),
        'sentiment_distribution': {
            'positive_%': round((positive / len(posts_data)) * 100, 1),
            'negative_%': round((negative / len(posts_data)) * 100, 1),
            'neutral_%': round((neutral / len(posts_data)) * 100, 1)
        }
    }

def get_tone(compound):
    """Determine tone from compound score"""
    if compound >= 0.5:
        return "Very Positive"
    elif compound >= 0.1:
        return "Positive"
    elif compound > -0.1:
        return "Neutral"
    elif compound > -0.5:
        return "Negative"
    else:
        return "Very Negative"

def analyze_topic(topic):
    """Complete forum discussion analysis for a topic"""
    print(f"\n🔍 Analyzing discussions on '{topic}'...")
    
    discussions = search_hacker_news(topic)
    if not discussions:
        print("❌ No discussions found!")
        return None
    
    print(f"📊 Analyzing {len(discussions)} discussions...")
    
    posts_data = [analyze_post_sentiment(post) for post in discussions]
    
    avg_sentiment = sum(p['sentiment_score'] for p in posts_data) / len(posts_data)
    overall_compound = sum(p['compound'] for p in posts_data) / len(posts_data)
    overall_sentiment = "Positive" if overall_compound > 0.05 else ("Negative" if overall_compound < -0.05 else "Neutral")
    
    trends = detect_emerging_trends(posts_data)
    health = assess_community_health(posts_data)
    
    return {
        'topic': topic,
        'analysis_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'total_posts': len(posts_data),
        'avg_sentiment_score': round(avg_sentiment, 2),
        'overall_sentiment': overall_sentiment,
        'overall_tone': get_tone(overall_compound),
        'posts': posts_data,
        'emerging_trends': trends,
        'community_health': health
    }

def save_search_result(results):
    """Save search results to CSV"""
    if not results:
        return
    
    health = results['community_health']
    trends = results['emerging_trends']
    
    row = {
        'Timestamp': results['analysis_timestamp'],
        'Topic': results['topic'],
        'Total_Posts_Analyzed': results['total_posts'],
        'Avg_Sentiment_Score': results['avg_sentiment_score'],
        'Overall_Sentiment': results['overall_sentiment'],
        'Tone': results['overall_tone'],
        'Community_Health_Score': health['health_score'],
        'Community_Health_Status': health['health_status'],
        'Positive_%': health['sentiment_distribution']['positive_%'],
        'Negative_%': health['sentiment_distribution']['negative_%'],
        'Neutral_%': health['sentiment_distribution']['neutral_%'],
        'Avg_Engagement': health['avg_engagement'],
        'Avg_Comments': health['avg_comments'],
        'Trend_Strength': trends['trend_strength'],
        'Unique_Topics': trends['unique_topics'],
        'Top_Category': health['category_distribution'].get(max(health['category_distribution'], key=health['category_distribution'].get), 'N/A') if health['category_distribution'] else 'N/A'
    }
    
    file_exists = os.path.isfile(SEARCH_CSV)
    
    with open(SEARCH_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
    
    print(f"✅ Results saved to {SEARCH_CSV}")

def save_detailed_results(results):
    """Save detailed results to JSON"""
    if not results:
        return
    
    data = []
    if os.path.isfile(DETAILED_JSON):
        with open(DETAILED_JSON, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
            except:
                data = []
    
    data.append(results)
    
    with open(DETAILED_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def compare_topics(topic1, topic2):
    """Compare discussions across two topics"""
    print(f"\n{'='*70}")
    print("📊 COMPARING TWO FORUM TOPICS...")
    print(f"{'='*70}")
    
    results1 = analyze_topic(topic1)
    if not results1:
        print(f"❌ Could not analyze '{topic1}'")
        return None
    
    results2 = analyze_topic(topic2)
    if not results2:
        print(f"❌ Could not analyze '{topic2}'")
        return None
    
    h1 = results1['community_health']
    h2 = results2['community_health']
    
    comparison = {
        'comparison_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'topic1': results1,
        'topic2': results2,
        'comparison_analysis': {
            'sentiment_difference': round(abs(results1['avg_sentiment_score'] - results2['avg_sentiment_score']), 2),
            'more_positive': topic1 if results1['avg_sentiment_score'] > results2['avg_sentiment_score'] else topic2,
            'health_difference': round(abs(h1['health_score'] - h2['health_score']), 1),
            'healthier_community': topic1 if h1['health_score'] > h2['health_score'] else topic2,
            'engagement_difference': round(abs(h1['avg_engagement'] - h2['avg_engagement']), 2),
            'more_engaged': topic1 if h1['avg_engagement'] > h2['avg_engagement'] else topic2
        }
    }
    
    return comparison

def save_comparison_result(comparison):
    """Save comparison result to CSV"""
    if not comparison:
        return
    
    t1 = comparison['topic1']
    t2 = comparison['topic2']
    h1 = t1['community_health']
    h2 = t2['community_health']
    comp = comparison['comparison_analysis']
    
    row = {
        'Timestamp': comparison['comparison_timestamp'],
        'Topic_1': t1['topic'],
        'Topic_1_Avg_Sentiment': t1['avg_sentiment_score'],
        'Topic_1_Health_Score': h1['health_score'],
        'Topic_1_Posts': t1['total_posts'],
        'Topic_2': t2['topic'],
        'Topic_2_Avg_Sentiment': t2['avg_sentiment_score'],
        'Topic_2_Health_Score': h2['health_score'],
        'Topic_2_Posts': t2['total_posts'],
        'Sentiment_Difference': comp['sentiment_difference'],
        'More_Positive': comp['more_positive'],
        'Health_Difference': comp['health_difference'],
        'Healthier_Community': comp['healthier_community'],
        'Engagement_Difference': comp['engagement_difference'],
        'More_Engaged': comp['more_engaged']
    }
    
    file_exists = os.path.isfile(COMPARISON_CSV)
    
    with open(COMPARISON_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
    
    print(f"✅ Comparison saved to {COMPARISON_CSV}")

def print_results(results):
    """Format and print analysis results"""
    if not results:
        return
    
    health = results['community_health']
    trends = results['emerging_trends']
    
    print("\n" + "="*70)
    print("💬 FORUMS & SOCIAL DISCUSSION ANALYSIS REPORT")
    print("="*70)
    
    print(f"\n🔍 TOPIC: {results['topic']}")
    print(f"📊 Posts Analyzed: {results['total_posts']}")
    
    print(f"\n⭐ OVERALL SENTIMENT:")
    print(f"   Sentiment Score: {results['avg_sentiment_score']}/10")
    print(f"   Overall Sentiment: {results['overall_sentiment']}")
    print(f"   Tone: {results['overall_tone']}")
    
    print(f"\n❤️ COMMUNITY HEALTH CHECK:")
    print(f"   Health Score: {health['health_score']}/100")
    print(f"   Health Status: {health['health_status']}")
    print(f"   Positive Discussions: {health['positive_discussions']} ({health['sentiment_distribution']['positive_%']}%)")
    print(f"   Negative Discussions: {health['negative_discussions']} ({health['sentiment_distribution']['negative_%']}%)")
    print(f"   Neutral Discussions: {health['neutral_discussions']} ({health['sentiment_distribution']['neutral_%']}%)")
    print(f"   Average Engagement: {health['avg_engagement']}")
    print(f"   Average Comments: {health['avg_comments']}")
    
    print(f"\n🏷️ DISCUSSION CATEGORIES:")
    for category, count in health['category_distribution'].items():
        pct = (count / results['total_posts']) * 100
        print(f"   • {category.capitalize()}: {count} posts ({pct:.1f}%)")
    
    print(f"\n📥 EMERGING TRENDS:")
    print(f"   Trend Strength: {trends['trend_strength']}")
    print(f"   Unique Topics: {trends['unique_topics']}")
    print(f"   Top Keywords:")
    for word, count in trends['trending_keywords'][:8]:
        print(f"      • {word}: {count} mentions")
    
    print(f"\n🔝 TOP DISCUSSIONS:")
    top_posts = sorted(results['posts'], key=lambda x: x['engagement'], reverse=True)[:3]
    for i, post in enumerate(top_posts, 1):
        print(f"\n   Post {i}:")
        print(f"   Title: {post['title']}")
        print(f"   Category: {post['category'].capitalize()}")
        print(f"   Sentiment: {post['sentiment_score']}/10")
        print(f"   Engagement: {post['engagement']} | Upvotes: {post['upvotes']} | Comments: {post['comments']}")
    
    print("\n" + "="*70 + "\n")

def print_comparison(comparison):
    """Format and print comparison results"""
    if not comparison:
        return
    
    t1 = comparison['topic1']
    t2 = comparison['topic2']
    h1 = t1['community_health']
    h2 = t2['community_health']
    comp = comparison['comparison_analysis']
    
    print("\n" + "="*70)
    print("📊 FORUM TOPICS COMPARISON REPORT")
    print("="*70)
    
    print(f"\n🔍 COMPARING TOPICS:")
    print(f"   Topic 1: {t1['topic']}")
    print(f"   Topic 2: {t2['topic']}")
    
    print(f"\n⭐ SENTIMENT COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   Score: {t1['avg_sentiment_score']}/10        Score: {t2['avg_sentiment_score']}/10")
    print(f"   🏆 More Positive: {comp['more_positive']}")
    
    print(f"\n❤️ COMMUNITY HEALTH COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   Score: {h1['health_score']}/100        Score: {h2['health_score']}/100")
    print(f"   Status: {h1['health_status']:<20} Status: {h2['health_status']:<20}")
    print(f"   🏆 Healthier: {comp['healthier_community']}")
    
    print(f"\n👥 ENGAGEMENT COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   Engagement: {h1['avg_engagement']:<20} Engagement: {h2['avg_engagement']:<20}")
    print(f"   🏆 More Engaged: {comp['more_engaged']}")
    
    print("\n" + "="*70 + "\n")

# Main program
if __name__ == "__main__":
    create_directories()
    
    print("\nSENTIMENT - 360 FORUMS & SOCIAL DISCUSSION ")
    print("="*70)
    print("Options:")
    print("  [1] Analyze Forum Topic")
    print("  [2] Compare Two Forum Topics")
    print("  [3] View Results Files")
    print("  [4] Exit")
    print("="*70 + "\n")
    
    while True:
        choice = input("Enter your choice (1-4): ").strip()
        
        if choice == '1':
            topic = input("Enter forum topic to analyze: ").strip()
            if topic:
                results = analyze_topic(topic)
                if results:
                    print_results(results)
                    save_search_result(results)
                    save_detailed_results(results)
        
        elif choice == '2':
            topic1 = input("Enter first forum topic: ").strip()
            topic2 = input("Enter second forum topic: ").strip()
            if topic1 and topic2:
                comparison = compare_topics(topic1, topic2)
                if comparison:
                    print_comparison(comparison)
                    save_comparison_result(comparison)
                    save_detailed_results(comparison)
        
        elif choice == '3':
            print("\n🔍 Results Files:")
            if os.path.isfile(SEARCH_CSV):
                print(f"   ✅ {SEARCH_CSV} - Topic analyses")
            else:
                print(f"   ❌ {SEARCH_CSV} - Not yet created")
            
            if os.path.isfile(COMPARISON_CSV):
                print(f"   ✅ {COMPARISON_CSV} - Topic comparisons")
            else:
                print(f"   ❌ {COMPARISON_CSV} - Not yet created")
            
            if os.path.isfile(DETAILED_JSON):
                print(f"   ✅ {DETAILED_JSON} - Detailed data\n")
            else:
                print(f"   ❌ {DETAILED_JSON} - Not yet created\n")
        
        elif choice == '4':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.\n")