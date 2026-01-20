import requests
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from datetime import datetime, timedelta
import json
import csv
import os
from collections import Counter
import re

sia = SentimentIntensityAnalyzer()

# NewsAPI Configuration
NEWS_API_KEY = "7045b03cac594f0ca7503633a256ae86"
NEWS_API_BASE = "https://newsapi.org/v2"

# File configurations
RESULTS_DIR = "news_analysis_results"
SEARCH_CSV = os.path.join(RESULTS_DIR, "news_searches.csv")
COMPARISON_CSV = os.path.join(RESULTS_DIR, "news_comparisons.csv")
DETAILED_JSON = os.path.join(RESULTS_DIR, "detailed_news_results.json")

# Global session
session = requests.Session()

def create_directories():
    """Create results directory"""
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

def search_news(topic, num_articles=30):
    """Search for news articles on a topic"""
    url = f"{NEWS_API_BASE}/everything"
    params = {
        'q': topic,
        'apiKey': NEWS_API_KEY,
        'pageSize': num_articles,
        'sortBy': 'publishedAt',
        'language': 'en'
    }
    
    try:
        response = session.get(url, params=params)
        response.raise_for_status()
        articles_data = response.json()['articles']
        
        if not articles_data:
            return []
        
        articles = []
        for art in articles_data:
            articles.append({
                'title': art.get('title', ''),
                'description': art.get('description', ''),
                'source': art.get('source', {}).get('name', 'Unknown'),
                'url': art.get('url', ''),
                'publish_date': art.get('publishedAt', ''),
                'content': art.get('content', ''),
                'image': art.get('urlToImage', '')
            })
        
        return articles
    except requests.exceptions.RequestException as e:
        print(f"❌ Error searching news: {e}")
        return []

def extract_keywords(text):
    """Extract keywords from text"""
    tokens = word_tokenize(text.lower())
    stop_words = set(stopwords.words('english'))
    keywords = [word for word in tokens if word.isalnum() and word not in stop_words and len(word) > 2]
    return keywords

def analyze_article_sentiment(article):
    """Analyze sentiment of a single article"""
    full_text = f"{article['title']} {article['description']} {article['content']}"
    scores = sia.polarity_scores(full_text)
    sentiment_score = ((scores['compound'] + 1) / 2) * 10
    
    return {
        'title': article['title'],
        'source': article['source'],
        'url': article['url'],
        'publish_date': article['publish_date'],
        'sentiment_score': round(sentiment_score, 2),
        'compound': round(scores['compound'], 3),
        'positive': round(scores['pos'], 3),
        'negative': round(scores['neg'], 3),
        'neutral': round(scores['neu'], 3)
    }

def detect_bias(articles_data):
    """Detect bias in news coverage"""
    if not articles_data:
        return {}
    
    # Count articles by source
    source_counts = Counter([art['source'] for art in articles_data])
    
    # Calculate sentiment by source
    source_sentiments = {}
    for art in articles_data:
        source = art['source']
        if source not in source_sentiments:
            source_sentiments[source] = []
        source_sentiments[source].append(art['sentiment_score'])
    
    source_avg_sentiment = {
        src: round(sum(scores) / len(scores), 2)
        for src, scores in source_sentiments.items()
    }
    
    # Detect bias
    bias_indicators = {
        'dominant_source': source_counts.most_common(1)[0][0],
        'dominant_source_count': source_counts.most_common(1)[0][1],
        'total_sources': len(source_counts),
        'source_distribution': dict(source_counts.most_common(5)),
        'source_sentiments': dict(sorted(source_avg_sentiment.items(), 
                                        key=lambda x: abs(x[1] - 5), reverse=True)),
        'most_positive_source': max(source_avg_sentiment.items(), 
                                   key=lambda x: x[1])[0] if source_avg_sentiment else 'N/A',
        'most_negative_source': min(source_avg_sentiment.items(), 
                                   key=lambda x: x[1])[0] if source_avg_sentiment else 'N/A'
    }
    
    return bias_indicators

def detect_hype_and_trend(articles_data):
    """Detect hype and trend based on articles"""
    if not articles_data:
        return {}
    
    # Extract keywords
    all_keywords = []
    for art in articles_data:
        words = extract_keywords(art['title'])
        all_keywords.extend(words)
    
    keyword_freq = Counter(all_keywords).most_common(10)
    
    # Sentiment trend
    positive_count = len([a for a in articles_data if a['sentiment_score'] > 6])
    negative_count = len([a for a in articles_data if a['sentiment_score'] < 4])
    neutral_count = len(articles_data) - positive_count - negative_count
    
    # Hype level
    avg_sentiment = sum(a['sentiment_score'] for a in articles_data) / len(articles_data)
    if avg_sentiment > 7:
        hype_level = "Very High (Extremely Positive Coverage)"
    elif avg_sentiment > 6:
        hype_level = "High (Mostly Positive)"
    elif avg_sentiment > 4:
        hype_level = "Moderate (Mixed Coverage)"
    elif avg_sentiment > 2:
        hype_level = "Low (Mostly Negative)"
    else:
        hype_level = "Very Low (Extremely Negative Coverage)"
    
    return {
        'avg_sentiment': round(avg_sentiment, 2),
        'hype_level': hype_level,
        'positive_articles': positive_count,
        'negative_articles': negative_count,
        'neutral_articles': neutral_count,
        'trending_keywords': keyword_freq,
        'sentiment_distribution': {
            'positive_%': round((positive_count / len(articles_data)) * 100, 1),
            'negative_%': round((negative_count / len(articles_data)) * 100, 1),
            'neutral_%': round((neutral_count / len(articles_data)) * 100, 1)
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
    """Complete news sentiment analysis for a topic"""
    print(f"\n🔍 Searching for news on '{topic}'...")
    
    articles = search_news(topic)
    if not articles:
        print("❌ No news articles found!")
        return None
    
    print(f"✅ Found {len(articles)} articles")
    print(f"📊 Analyzing sentiment...")
    
    # Analyze each article
    articles_data = [analyze_article_sentiment(art) for art in articles]
    
    # Overall analysis
    avg_sentiment = sum(a['sentiment_score'] for a in articles_data) / len(articles_data)
    overall_compound = sum(a['compound'] for a in articles_data) / len(articles_data)
    overall_sentiment = "Positive" if overall_compound > 0.05 else ("Negative" if overall_compound < -0.05 else "Neutral")
    
    # Bias analysis
    bias_analysis = detect_bias(articles_data)
    
    # Hype & trend analysis
    hype_trend = detect_hype_and_trend(articles_data)
    
    return {
        'topic': topic,
        'analysis_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'total_articles': len(articles_data),
        'avg_sentiment_score': round(avg_sentiment, 2),
        'overall_sentiment': overall_sentiment,
        'overall_tone': get_tone(overall_compound),
        'articles': articles_data,
        'bias_analysis': bias_analysis,
        'hype_and_trend': hype_trend
    }

def save_search_result(results):
    """Save search results to CSV"""
    if not results:
        return
    
    row = {
        'Timestamp': results['analysis_timestamp'],
        'Topic': results['topic'],
        'Total_Articles_Analyzed': results['total_articles'],
        'Avg_Sentiment_Score': results['avg_sentiment_score'],
        'Overall_Sentiment': results['overall_sentiment'],
        'Tone': results['overall_tone'],
        'Hype_Level': results['hype_and_trend']['hype_level'],
        'Positive_%': results['hype_and_trend']['sentiment_distribution']['positive_%'],
        'Negative_%': results['hype_and_trend']['sentiment_distribution']['negative_%'],
        'Neutral_%': results['hype_and_trend']['sentiment_distribution']['neutral_%'],
        'Dominant_Source': results['bias_analysis'].get('dominant_source', 'N/A'),
        'Most_Positive_Source': results['bias_analysis'].get('most_positive_source', 'N/A'),
        'Most_Negative_Source': results['bias_analysis'].get('most_negative_source', 'N/A'),
        'Total_Unique_Sources': results['bias_analysis'].get('total_sources', 0)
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
    """Compare sentiment across two topics"""
    print(f"\n{'='*70}")
    print("📊 COMPARING TWO NEWS TOPICS...")
    print(f"{'='*70}")
    
    results1 = analyze_topic(topic1)
    if not results1:
        print(f"❌ Could not analyze '{topic1}'")
        return None
    
    results2 = analyze_topic(topic2)
    if not results2:
        print(f"❌ Could not analyze '{topic2}'")
        return None
    
    comparison = {
        'comparison_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'topic1': results1,
        'topic2': results2,
        'comparison_analysis': {
            'sentiment_difference': round(abs(results1['avg_sentiment_score'] - results2['avg_sentiment_score']), 2),
            'more_positive': topic1 if results1['avg_sentiment_score'] > results2['avg_sentiment_score'] else topic2,
            'hype_difference': results1['hype_and_trend']['hype_level'] + ' vs ' + results2['hype_and_trend']['hype_level'],
            'coverage_difference': abs(results1['total_articles'] - results2['total_articles'])
        }
    }
    
    return comparison

def save_comparison_result(comparison):
    """Save comparison result to CSV"""
    if not comparison:
        return
    
    t1 = comparison['topic1']
    t2 = comparison['topic2']
    comp = comparison['comparison_analysis']
    
    row = {
        'Timestamp': comparison['comparison_timestamp'],
        'Topic_1': t1['topic'],
        'Topic_1_Avg_Sentiment': t1['avg_sentiment_score'],
        'Topic_1_Overall_Sentiment': t1['overall_sentiment'],
        'Topic_1_Hype_Level': t1['hype_and_trend']['hype_level'],
        'Topic_1_Articles': t1['total_articles'],
        'Topic_2': t2['topic'],
        'Topic_2_Avg_Sentiment': t2['avg_sentiment_score'],
        'Topic_2_Overall_Sentiment': t2['overall_sentiment'],
        'Topic_2_Hype_Level': t2['hype_and_trend']['hype_level'],
        'Topic_2_Articles': t2['total_articles'],
        'Sentiment_Difference': comp['sentiment_difference'],
        'More_Positive_Topic': comp['more_positive'],
        'Coverage_Difference': comp['coverage_difference']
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
    
    print("\n" + "="*70)
    print("📰 NEWS SENTIMENT ANALYSIS REPORT")
    print("="*70)
    
    print(f"\n🔍 TOPIC: {results['topic']}")
    print(f"📊 Articles Analyzed: {results['total_articles']}")
    
    print(f"\n⭐ OVERALL SENTIMENT:")
    print(f"   Sentiment Score: {results['avg_sentiment_score']}/10")
    print(f"   Overall Sentiment: {results['overall_sentiment']}")
    print(f"   Tone: {results['overall_tone']}")
    
    hype = results['hype_and_trend']
    print(f"\n📥 HYPE & TREND ANALYSIS:")
    print(f"   Hype Level: {hype['hype_level']}")
    print(f"   Positive Articles: {hype['positive_articles']} ({hype['sentiment_distribution']['positive_%']}%)")
    print(f"   Negative Articles: {hype['negative_articles']} ({hype['sentiment_distribution']['negative_%']}%)")
    print(f"   Neutral Articles: {hype['neutral_articles']} ({hype['sentiment_distribution']['neutral_%']}%)")
    print(f"\n   📖 Trending Keywords:")
    for word, count in hype['trending_keywords'][:5]:
        print(f"      • {word}: {count} mentions")
    
    bias = results['bias_analysis']
    print(f"\n📡 BIAS & SOURCE ANALYSIS:")
    print(f"   Total Unique Sources: {bias['total_sources']}")
    print(f"   Dominant Source: {bias['dominant_source']} ({bias['dominant_source_count']} articles)")
    print(f"   Most Positive Source: {bias['most_positive_source']}")
    print(f"   Most Negative Source: {bias['most_negative_source']}")
    print(f"\n   Top Sources Coverage:")
    for source, count in list(bias['source_distribution'].items())[:3]:
        print(f"      • {source}: {count} articles")
    
    print(f"\n📰 TOP ARTICLES:")
    for i, art in enumerate(results['articles'][:3], 1):
        print(f"\n   Article {i}:")
        print(f"   Title: {art['title'][:70]}")
        print(f"   Source: {art['source']}")
        print(f"   Sentiment: {art['sentiment_score']}/10")
        print(f"   URL: {art['url'][:50]}...")
    
    print("\n" + "="*70 + "\n")

def print_comparison(comparison):
    """Format and print comparison results"""
    if not comparison:
        return
    
    t1 = comparison['topic1']
    t2 = comparison['topic2']
    comp = comparison['comparison_analysis']
    
    print("\n" + "="*70)
    print("📊 NEWS TOPICS COMPARISON REPORT")
    print("="*70)
    
    print(f"\n🔍 COMPARING TOPICS:")
    print(f"   Topic 1: {t1['topic']}")
    print(f"   Topic 2: {t2['topic']}")
    
    print(f"\n⭐ SENTIMENT COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   Score: {t1['avg_sentiment_score']}/10        Score: {t2['avg_sentiment_score']}/10")
    print(f"   Sentiment: {t1['overall_sentiment']:<20} vs {t2['overall_sentiment']:<20}")
    print(f"   🏆 More Positive: {comp['more_positive']}")
    
    print(f"\n📥 HYPE COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   {t1['hype_and_trend']['hype_level']:<30} vs {t2['hype_and_trend']['hype_level']:<30}")
    
    print(f"\n📺 COVERAGE COMPARISON:")
    print(f"   {t1['topic']:<30} vs {t2['topic']:<30}")
    print(f"   Articles: {t1['total_articles']:<30} Articles: {t2['total_articles']:<30}")
    
    print("\n" + "="*70 + "\n")

# Main program
if __name__ == "__main__":
    if NEWS_API_KEY == "YOUR_NEWS_API_KEY":
        print("⚠️ SETUP REQUIRED:")
        print("1. Go to: https://newsapi.org")
        print("2. Sign up for a free account")
        print("3. Get your API key")
        print("4. Replace 'YOUR_NEWS_API_KEY' in the script with your key\n")
    else:
        create_directories()
        
        print("\n🎯 NEWS SENTIMENT ANALYZER WITH BIAS DETECTION")
        print("="*70)
        print("Options:")
        print("  [1] Analyze Sentiment for a News Topic")
        print("  [2] Compare Two News Topics")
        print("  [3] View Results Files")
        print("  [4] Exit")
        print("="*70 + "\n")
        
        while True:
            choice = input("Enter your choice (1-4): ").strip()
            
            if choice == '1':
                topic = input("Enter news topic: ").strip()
                if topic:
                    results = analyze_topic(topic)
                    if results:
                        print_results(results)
                        save_search_result(results)
                        save_detailed_results(results)
            
            elif choice == '2':
                topic1 = input("Enter first news topic: ").strip()
                topic2 = input("Enter second news topic: ").strip()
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