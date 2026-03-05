from typing import List
from schemas.models import Recommendation
from utils.client import Client

class GapDetector:
    def __init__(self):
        self.llm = Client()
    
    def check_gaps(self, recommendations: List[Recommendation], user_query) -> str:
        if not recommendations:
            return "No products meet any criteria. Please try different requirements."
        
        # Check if any product has high match score
        high_score_matches = [r for r in recommendations if r.match_score >= 0.7]
        
        if not high_score_matches:
            best_match = recommendations[0]
            return f"No products meet all criteria. Best alternative: {best_match.product.name} (Match: {best_match.match_score:.1%}) - {best_match.rationale}"
        
        return ""

    def suggest_alternatives(self, user_query, all_products):
        prompt = f"""
        User query: "{user_query}"
        
        No perfect matches found in our catalog. Suggest what type of product 
        would better fit their needs and any alternative approaches.
        
        Provide 2-3 suggestions for alternative products or features to look for.
        
        Suggestions:
        """
        
        return self.llm.generate_content(prompt)