import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import re

# Initialize VADER sentiment analyzer
sia = SentimentIntensityAnalyzer()

def extract_keywords(text):
    """Extract sentiment-bearing keywords from text"""
    # Tokenize and clean
    tokens = word_tokenize(text.lower())
    stop_words = set(stopwords.words('english'))
    
    # Filter out stopwords and punctuation
    keywords = [word for word in tokens if word.isalnum() and word not in stop_words]
    
    # Get sentiment scores for each keyword
    keyword_sentiments = {}
    for keyword in set(keywords):
        scores = sia.polarity_scores(keyword)
        if scores['compound'] != 0:  # Only include words with sentiment
            keyword_sentiments[keyword] = scores['compound']
    
    # Sort by sentiment strength
    sorted_keywords = sorted(keyword_sentiments.items(), 
                            key=lambda x: abs(x[1]), reverse=True)
    
    return sorted_keywords[:5]  # Return top 5 sentiment-bearing keywords

def get_tone(scores):
    """Determine tone based on sentiment scores"""
    compound = scores['compound']
    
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

def analyze_sentiment(text):
    """Main function to analyze sentiment"""
    
    # Get VADER scores
    scores = sia.polarity_scores(text)
    
    # Extract keywords
    keywords = extract_keywords(text)
    
    # Convert compound score (-1 to 1) to 0-10 scale
    compound = scores['compound']
    sentiment_score_10 = ((compound + 1) / 2) * 10
    
    # Determine overall sentiment
    if compound >= 0.05:
        overall_sentiment = "Positive"
    elif compound <= -0.05:
        overall_sentiment = "Negative"
    else:
        overall_sentiment = "Neutral"
    
    # Get tone
    tone = get_tone(scores)
    
    return {
        'keywords': keywords,
        'sentiment_score': round(sentiment_score_10, 2),
        'overall_sentiment': overall_sentiment,
        'tone': tone,
        'raw_scores': scores
    }

def print_results(results):
    """Format and print results nicely"""
    print("\n" + "="*50)
    print("SENTIMENT ANALYSIS RESULTS")
    print("="*50)
    
    print(f"\n📊 Sentiment Score (0-10): {results['sentiment_score']}")
    print(f"💭 Overall Sentiment: {results['overall_sentiment']}")
    print(f"🎭 Tone: {results['tone']}")
    
    if results['keywords']:
        print(f"\n📖 Important Keywords:")
        for word, score in results['keywords']:
            sentiment = "+" if score > 0 else ""
            print(f"   • {word}: {sentiment}{score:.2f}")
    
    print(f"\n📈 Detailed Scores:")
    print(f"   • Positive: {results['raw_scores']['pos']:.2%}")
    print(f"   • Negative: {results['raw_scores']['neg']:.2%}")
    print(f"   • Neutral: {results['raw_scores']['neu']:.2%}")
    print("="*50 + "\n")

# Main program
if __name__ == "__main__":
    print("\n🎯 SENTIMENT ANALYZER (VADER)")
    print("Enter text to analyze (or 'quit' to exit)\n")
    
    while True:
        user_input = input("Enter text: ").strip()
        
        if user_input.lower() == 'quit':
            print("Goodbye!")
            break
        
        if not user_input:
            print("Please enter some text.\n")
            continue
        
        results = analyze_sentiment(user_input)
        print_results(results)