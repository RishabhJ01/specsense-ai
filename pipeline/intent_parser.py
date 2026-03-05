import re
from typing import List, Dict, Any
from schemas.models import UserQuery
from utils.client import Client

class IntentParser:
    def __init__(self):
        self.llm = Client()
    
    def parse_query(self, query_text: str, user_profile=None) -> UserQuery:
        # Extract hard constraints using regex patterns
        extracted_constraints = self._extract_hard_constraints(query_text)
        
        # Use simple keyword extraction first, only use API if needed
        soft_preferences = self._simple_soft_preference_extraction(query_text)
        
        user_context = {}
        if user_profile:
            user_context = {
                'budget_range': user_profile.budget_range,
                'preferences': user_profile.preferences,
                'interests': user_profile.interests
            }
        
        return UserQuery(
            query_text=query_text,
            extracted_constraints=extracted_constraints,
            soft_preferences=soft_preferences,
            user_context=user_context
        )
    
    def _extract_hard_constraints(self, query_text: str) -> Dict[str, Any]:
        constraints = {}
        
        # Budget patterns
        budget_patterns = [
            r'under\s*[₹$]?\s*(\d+[kK]?|\d+\.?\d*)',
            r'less than\s*[₹$]?\s*(\d+[kK]?|\d+\.?\d*)',
            r'within\s*[₹$]?\s*(\d+[kK]?|\d+\.?\d*)',
            r'budget\s*[₹$]?\s*(\d+[kK]?|\d+\.?\d*)'
        ]
        
        for pattern in budget_patterns:
            match = re.search(pattern, query_text, re.IGNORECASE)
            if match:
                budget = match.group(1)
                constraints['max_price'] = self._parse_budget(budget)
                break
        
        # Weight patterns
        if re.search(r'lightweight|light|portable', query_text, re.IGNORECASE):
            constraints['weight_preference'] = 'light'
        elif re.search(r'heavy|large|big', query_text, re.IGNORECASE):
            constraints['weight_preference'] = 'heavy'
        
        return constraints
    
    def _parse_budget(self, budget_str: str) -> float:
        budget_str = budget_str.lower().replace('k', '000')
        try:
            return float(budget_str)
        except:
            return 50000.0  # default budget
    
    def _simple_soft_preference_extraction(self, query: str) -> List[str]:
        """Extract soft preferences using simple keyword matching"""
        preferences = []
        query_lower = query.lower()
        
        # Simple keyword mapping
        keyword_map = {
            'coding': ['coding', 'programming', 'development', 'software'],
            'battery': ['battery', 'backup', 'power', 'long lasting'],
            'gaming': ['gaming', 'games', 'graphics', 'performance'],
            'travel': ['travel', 'portable', 'lightweight', 'compact'],
            'camera': ['camera', 'photo', 'photography', 'picture'],
            'business': ['business', 'professional', 'work', 'office'],
            'entertainment': ['entertainment', 'movies', 'video', 'streaming']
        }
        
        for category, keywords in keyword_map.items():
            if any(keyword in query_lower for keyword in keywords):
                preferences.append(category)
        
        # If no preferences found with simple method, use API as fallback
        if not preferences:
            return self._extract_soft_preferences_with_api(query)
        
        return preferences
    
    def _extract_soft_preferences_with_api(self, query: str) -> List[str]:
        """Use API as fallback for soft preference extraction"""
        prompt = f"""
        Extract soft preferences from: "{query}"
        Return only comma-separated key phrases.
        Extract:
        """
        
        response = self.llm.generate_content(prompt)
        preferences = [pref.strip() for pref in response.split(',') if pref.strip()]
        return preferences if preferences else ['general use']