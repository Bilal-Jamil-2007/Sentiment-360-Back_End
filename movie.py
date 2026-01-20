import requests
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from datetime import datetime
import json
import csv
import os

sia = SentimentIntensityAnalyzer()

# TMDB API Configuration
TMDB_API_KEY = "31860603878a9952ae5ebb16c48d5a5d"
TMDB_BASE_URL = "https://api.themoviedb.org/3"

# File configurations
RESULTS_DIR = "movie_analysis_results"
SEARCH_CSV = os.path.join(RESULTS_DIR, "movie_searches.csv")
COMPARISON_CSV = os.path.join(RESULTS_DIR, "movie_comparisons.csv")
DETAILED_JSON = os.path.join(RESULTS_DIR, "detailed_results.json")

# Global session
session = requests.Session()

def create_directories():
    """Create results directory"""
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)

def search_movie(movie_name):
    """Search for a movie by name"""
    url = f"{TMDB_BASE_URL}/search/movie"
    params = {
        'api_key': TMDB_API_KEY,
        'query': movie_name
    }
    
    try:
        response = session.get(url, params=params)
        response.raise_for_status()
        results = response.json()['results']
        
        if not results:
            return None
        return results[0]
    except requests.exceptions.RequestException as e:
        print(f"❌ Error searching movie: {e}")
        return None

def get_movie_details(movie_id):
    """Get detailed information about a movie"""
    url = f"{TMDB_BASE_URL}/movie/{movie_id}"
    params = {
        'api_key': TMDB_API_KEY,
        'append_to_response': 'reviews,credits'
    }
    
    try:
        response = session.get(url, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching movie details: {e}")
        return None

def get_director(crew):
    """Extract director from crew list"""
    for person in crew:
        if person.get('job') == 'Director':
            return person.get('name')
    return "N/A"

def get_cast(cast_list):
    """Extract top 3 cast members"""
    return [actor['name'] for actor in cast_list[:3]]

def analyze_review_sentiment(review_text):
    """Analyze sentiment of a single review"""
    scores = sia.polarity_scores(review_text)
    sentiment_score = ((scores['compound'] + 1) / 2) * 10
    
    return {
        'score': round(sentiment_score, 2),
        'compound': scores['compound'],
        'raw_scores': scores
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

def analyze_movie(movie_name):
    """Complete movie sentiment analysis"""
    print(f"\n🎬 Searching for '{movie_name}'...")
    
    search_result = search_movie(movie_name)
    if not search_result:
        print("❌ Movie not found!")
        return None
    
    movie_id = search_result['id']
    print(f"✅ Found: {search_result['title']}")
    
    movie_data = get_movie_details(movie_id)
    if not movie_data:
        return None
    
    movie_info = {
        'title': movie_data.get('title'),
        'movie_id': movie_id,
        'release_date': movie_data.get('release_date'),
        'overview': movie_data.get('overview'),
        'runtime': movie_data.get('runtime'),
        'genres': [g['name'] for g in movie_data.get('genres', [])],
        'director': get_director(movie_data.get('credits', {}).get('crew', [])),
        'cast': get_cast(movie_data.get('credits', {}).get('cast', []))
    }
    
    tmdb_rating = movie_data.get('vote_average', 0)
    reviews = movie_data.get('reviews', {}).get('results', [])
    
    review_sentiments = []
    if reviews:
        print(f"📖 Analyzing {len(reviews)} reviews...")
        for review in reviews:
            sentiment = analyze_review_sentiment(review['content'])
            review_sentiments.append(sentiment)
    
    if review_sentiments:
        avg_sentiment_score = sum(r['score'] for r in review_sentiments) / len(review_sentiments)
        avg_compound = sum(r['compound'] for r in review_sentiments) / len(review_sentiments)
    else:
        avg_sentiment_score = (tmdb_rating / 10) * 10
        avg_compound = (tmdb_rating - 5) / 5
    
    overall_sentiment = "Positive" if avg_compound > 0.05 else ("Negative" if avg_compound < -0.05 else "Neutral")
    tone = get_tone(avg_compound)
    
    return {
        'movie_info': movie_info,
        'tmdb_rating': round(tmdb_rating, 1),
        'sentiment_score': round(avg_sentiment_score, 2),
        'overall_sentiment': overall_sentiment,
        'tone': tone,
        'review_count': len(review_sentiments),
        'reviews': reviews[:5],
        'avg_compound': round(avg_compound, 3),
        'analysis_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

def save_search_result(results):
    """Save single movie search result to CSV"""
    if not results:
        return
    
    movie_info = results['movie_info']
    
    row = {
        'Timestamp': results['analysis_timestamp'],
        'Movie_Title': movie_info['title'],
        'Release_Date': movie_info['release_date'],
        'Director': movie_info['director'],
        'Genres': ', '.join(movie_info['genres']),
        'TMDB_Rating': results['tmdb_rating'],
        'Sentiment_Score': results['sentiment_score'],
        'Overall_Sentiment': results['overall_sentiment'],
        'Tone': results['tone'],
        'Reviews_Analyzed': results['review_count']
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

def compare_movies(movie_name1, movie_name2):
    """Compare two movies"""
    print(f"\n{'='*60}")
    print("📊 COMPARING TWO MOVIES...")
    print(f"{'='*60}")
    
    results1 = analyze_movie(movie_name1)
    if not results1:
        print(f"❌ Could not analyze '{movie_name1}'")
        return None
    
    results2 = analyze_movie(movie_name2)
    if not results2:
        print(f"❌ Could not analyze '{movie_name2}'")
        return None
    
    comparison = {
        'comparison_timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'movie1': results1,
        'movie2': results2,
        'comparison_analysis': analyze_comparison(results1, results2)
    }
    
    return comparison

def analyze_comparison(results1, results2):
    """Analyze differences between two movies"""
    movie1_title = results1['movie_info']['title']
    movie2_title = results2['movie_info']['title']
    
    rating_diff = results1['tmdb_rating'] - results2['tmdb_rating']
    sentiment_diff = results1['sentiment_score'] - results2['sentiment_score']
    
    if rating_diff > 0:
        rating_winner = movie1_title
    elif rating_diff < 0:
        rating_winner = movie2_title
    else:
        rating_winner = "Tie"
    
    if sentiment_diff > 0:
        sentiment_winner = movie1_title
    elif sentiment_diff < 0:
        sentiment_winner = movie2_title
    else:
        sentiment_winner = "Tie"
    
    return {
        'rating_difference': round(abs(rating_diff), 2),
        'rating_winner': rating_winner,
        'sentiment_difference': round(abs(sentiment_diff), 2),
        'sentiment_winner': sentiment_winner,
        'better_rated': movie1_title if results1['tmdb_rating'] > results2['tmdb_rating'] else movie2_title,
        'better_sentiment': movie1_title if results1['sentiment_score'] > results2['sentiment_score'] else movie2_title
    }

def save_comparison_result(comparison):
    """Save comparison result to CSV"""
    if not comparison:
        return
    
    r1 = comparison['movie1']
    r2 = comparison['movie2']
    comp = comparison['comparison_analysis']
    
    row = {
        'Timestamp': comparison['comparison_timestamp'],
        'Movie_1': r1['movie_info']['title'],
        'Movie_1_TMDB_Rating': r1['tmdb_rating'],
        'Movie_1_Sentiment_Score': r1['sentiment_score'],
        'Movie_1_Sentiment': r1['overall_sentiment'],
        'Movie_2': r2['movie_info']['title'],
        'Movie_2_TMDB_Rating': r2['tmdb_rating'],
        'Movie_2_Sentiment_Score': r2['sentiment_score'],
        'Movie_2_Sentiment': r2['overall_sentiment'],
        'Rating_Difference': comp['rating_difference'],
        'Higher_Rated': comp['rating_winner'],
        'Sentiment_Difference': comp['sentiment_difference'],
        'Better_Sentiment': comp['sentiment_winner']
    }
    
    file_exists = os.path.isfile(COMPARISON_CSV)
    
    with open(COMPARISON_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
    
    print(f"✅ Comparison saved to {COMPARISON_CSV}")

def print_results(results):
    """Format and print movie analysis results"""
    if not results:
        return
    
    info = results['movie_info']
    
    print("\n" + "="*60)
    print("🎬 MOVIE SENTIMENT ANALYSIS REPORT")
    print("="*60)
    
    print(f"\n📺️ MOVIE DETAILS:")
    print(f"   Title: {info['title']}")
    print(f"   Release Date: {info['release_date']}")
    print(f"   Runtime: {info['runtime']} minutes")
    print(f"   Director: {info['director']}")
    print(f"   Genres: {', '.join(info['genres'])}")
    print(f"   Cast: {', '.join(info['cast'])}")
    print(f"\n   Plot: {info['overview'][:150]}...")
    
    print(f"\n⭐ RATINGS:")
    print(f"   TMDB Rating: {results['tmdb_rating']}/10")
    print(f"   Public Opinion Score: {results['sentiment_score']}/10")
    
    print(f"\n💭 SENTIMENT ANALYSIS:")
    print(f"   Overall Sentiment: {results['overall_sentiment']}")
    print(f"   Tone: {results['tone']}")
    print(f"   Reviews Analyzed: {results['review_count']}")
    
    if results['reviews']:
        print(f"\n📝 SAMPLE REVIEWS:")
        for i, review in enumerate(results['reviews'][:2], 1):
            author = review.get('author', 'Anonymous')
            print(f"\n   Review {i} - {author}")
            print(f"   {review['content'][:200]}...")
    
    print("\n" + "="*60 + "\n")

def print_comparison(comparison):
    """Format and print comparison results"""
    if not comparison:
        return
    
    r1 = comparison['movie1']
    r2 = comparison['movie2']
    comp = comparison['comparison_analysis']
    
    print("\n" + "="*70)
    print("🎬 MOVIE COMPARISON ANALYSIS REPORT")
    print("="*70)
    
    print(f"\n📊 RATINGS COMPARISON:")
    print(f"   {r1['movie_info']['title']:<30} vs {r2['movie_info']['title']:<30}")
    print(f"   TMDB: {r1['tmdb_rating']}/10 ({'+' if r1['tmdb_rating'] > r2['tmdb_rating'] else ''}{r1['tmdb_rating'] - r2['tmdb_rating']:.1f})")
    print(f"   TMDB: {r2['tmdb_rating']}/10")
    print(f"   🏆 Higher Rated: {comp['rating_winner']}")
    
    print(f"\n💭 SENTIMENT COMPARISON:")
    print(f"   {r1['movie_info']['title']:<30} vs {r2['movie_info']['title']:<30}")
    print(f"   Score: {r1['sentiment_score']}/10")
    print(f"   Score: {r2['sentiment_score']}/10")
    print(f"   Sentiment: {r1['overall_sentiment']:<20} vs {r2['overall_sentiment']:<20}")
    print(f"   🏆 Better Sentiment: {comp['sentiment_winner']}")
    
    print("\n" + "="*70 + "\n")

# Main program
if __name__ == "__main__":
    if TMDB_API_KEY == "YOUR_TMDB_API_KEY":
        print("⚠️ SETUP REQUIRED:")
        print("1. Go to: https://www.themoviedb.org/settings/api")
        print("2. Sign up for a free account")
        print("3. Get your API key")
        print("4. Replace 'YOUR_TMDB_API_KEY' in the script with your key\n")
    else:
        create_directories()
        
        print("\n🎯 MOVIE SENTIMENT ANALYZER WITH COMPARISON")
        print("="*60)
        print("Options:")
        print("  [1] Search & Analyze a Single Movie")
        print("  [2] Compare Two Movies")
        print("  [3] View Results Files")
        print("  [4] Exit")
        print("="*60 + "\n")
        
        while True:
            choice = input("Enter your choice (1-4): ").strip()
            
            if choice == '1':
                movie_name = input("Enter movie name: ").strip()
                if movie_name:
                    results = analyze_movie(movie_name)
                    if results:
                        print_results(results)
                        save_search_result(results)
                        save_detailed_results(results)
            
            elif choice == '2':
                movie1 = input("Enter first movie name: ").strip()
                movie2 = input("Enter second movie name: ").strip()
                if movie1 and movie2:
                    comparison = compare_movies(movie1, movie2)
                    if comparison:
                        print_comparison(comparison)
                        save_comparison_result(comparison)
                        save_detailed_results(comparison)
            
            elif choice == '3':
                print("\n🔍 Results Files:")
                if os.path.isfile(SEARCH_CSV):
                    print(f"   ✅ {SEARCH_CSV} - Individual searches")
                else:
                    print(f"   ❌ {SEARCH_CSV} - Not yet created")
                
                if os.path.isfile(COMPARISON_CSV):
                    print(f"   ✅ {COMPARISON_CSV} - Comparisons")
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