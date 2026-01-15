"""
Email Classification Service using NLP/NLU
"""
from typing import Tuple, Dict
import re
from enum import Enum
from textblob import TextBlob


class EmailCategory(str, Enum):
    """Email categories for classification"""
    BILLING = "billing"
    TECHNICAL = "technical"
    GENERAL = "general"
    COMPLAINT = "complaint"
    FEATURE_REQUEST = "feature_request"
    URGENT = "urgent"
    SPAM = "spam"


class Sentiment(str, Enum):
    """Sentiment types"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class EmailClassifier:
    """
    Email classifier using rule-based and pattern matching.
    In production, this would be replaced with a trained ML model.
    """
    
    def __init__(self):
        """Initialize classifier with keyword patterns"""
        self.category_keywords = {
            EmailCategory.BILLING: [
                'invoice', 'payment', 'bill', 'charge', 'refund', 
                'subscription', 'pricing', 'cost', 'fee', 'transaction'
            ],
            EmailCategory.TECHNICAL: [
                'error', 'bug', 'crash', 'not working', 'issue', 'problem',
                'api', 'integration', 'login', 'access', 'connection'
            ],
            EmailCategory.COMPLAINT: [
                'disappointed', 'unhappy', 'terrible', 'worst', 'angry',
                'frustrated', 'unacceptable', 'disgusted', 'horrible'
            ],
            EmailCategory.FEATURE_REQUEST: [
                'feature', 'suggestion', 'would like', 'could you add',
                'enhancement', 'improvement', 'request', 'wish'
            ],
            EmailCategory.URGENT: [
                'urgent', 'asap', 'emergency', 'critical', 'immediately',
                'help', 'please hurry', 'time sensitive'
            ],
            EmailCategory.SPAM: [
                'unsubscribe', 'click here', 'buy now', 'limited offer',
                'congratulations', 'winner', 'free money'
            ],
            EmailCategory.GENERAL: [
                'question', 'inquiry', 'information', 'help', 'support'
            ]
        }
        
        self.urgent_patterns = [
            r'urgent',
            r'asap',
            r'emergency',
            r'critical',
            r'immediately',
            r'time.?sensitive'
        ]
    
    def classify(self, subject: str, body: str) -> Tuple[str, float, str, bool]:
        """
        Classify email into category with confidence score
        
        Args:
            subject: Email subject
            body: Email body
            
        Returns:
            Tuple of (category, confidence_score, sentiment, needs_escalation)
        """
        # Combine subject and body with more weight on subject
        text = f"{subject} {subject} {body}".lower()
        
        # Calculate category scores
        category_scores = {}
        for category, keywords in self.category_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                category_scores[category] = score
        
        # Determine primary category
        if not category_scores:
            category = EmailCategory.GENERAL
            confidence = 0.5
        else:
            category = max(category_scores, key=category_scores.get)
            total_matches = sum(category_scores.values())
            confidence = min(category_scores[category] / (total_matches + 1), 0.95)
        
        # Adjust for urgent keywords
        is_urgent = any(re.search(pattern, text) for pattern in self.urgent_patterns)
        if is_urgent and category != EmailCategory.URGENT:
            # If urgent keywords found, boost confidence
            confidence = min(confidence + 0.1, 0.95)
        
        # Sentiment analysis
        sentiment = self._analyze_sentiment(f"{subject} {body}")
        
        # Determine if needs escalation
        needs_escalation = self._needs_escalation(
            category, confidence, sentiment, is_urgent
        )
        
        return category.value, confidence, sentiment, needs_escalation
    
    def _analyze_sentiment(self, text: str) -> str:
        """
        Analyze sentiment of text
        
        Args:
            text: Text to analyze
            
        Returns:
            Sentiment (positive, negative, neutral)
        """
        try:
            # Use TextBlob for simple sentiment analysis
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            
            if polarity > 0.1:
                return Sentiment.POSITIVE.value
            elif polarity < -0.1:
                return Sentiment.NEGATIVE.value
            else:
                return Sentiment.NEUTRAL.value
        except:
            return Sentiment.NEUTRAL.value
    
    def _needs_escalation(
        self, 
        category: str, 
        confidence: float, 
        sentiment: str,
        is_urgent: bool
    ) -> bool:
        """
        Determine if email needs escalation to human agent
        
        Args:
            category: Email category
            confidence: Classification confidence score
            sentiment: Email sentiment
            is_urgent: Whether email is marked urgent
            
        Returns:
            Boolean indicating if escalation is needed
        """
        # Low confidence needs human review
        if confidence < 0.6:
            return True
        
        # Urgent emails need escalation
        if is_urgent or category == EmailCategory.URGENT:
            return True
        
        # Complaints with negative sentiment need escalation
        if category == EmailCategory.COMPLAINT and sentiment == Sentiment.NEGATIVE.value:
            return True
        
        # Technical issues with high urgency
        if category == EmailCategory.TECHNICAL and sentiment == Sentiment.NEGATIVE.value:
            return True
        
        return False


class AdvancedEmailClassifier:
    """
    Advanced classifier using transformer models (optional)
    This would use pre-trained models like BERT for better accuracy
    """
    
    def __init__(self, model_name: str = "bert-base-uncased"):
        """Initialize with transformer model"""
        self.model_name = model_name
        # In production, load actual transformer model here
        # from transformers import pipeline
        # self.classifier = pipeline("text-classification", model=model_name)
        pass
    
    def classify(self, subject: str, body: str):
        """
        Classify using transformer model
        This is a placeholder for actual implementation
        """
        # In production:
        # text = f"{subject} [SEP] {body}"
        # result = self.classifier(text)
        # return result
        pass
