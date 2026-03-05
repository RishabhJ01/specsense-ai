import pandas as pd
from typing import List, Dict
from schemas.models import Product, UserQuery, Recommendation
from utils.client import Client

class MatchingEngine:
    def __init__(self, products_df: pd.DataFrame):
        self.products_df = products_df
        self.llm = Client()
    
    def find_matches(self, user_query: UserQuery) -> List[Recommendation]:
        products = self._df_to_products()
        scored_products = []
        
        filtered_products = self._pre_filter_products(products, user_query)
        
        for product in filtered_products[:5]:  # Reduced to 5 products
            score, hard_matches, soft_matches, trade_offs, unmet = self._score_product(
                product, user_query
            )
            
            if score >= 0.2:
                insights = self._generate_complete_insight(
                    product, user_query, hard_matches, soft_matches, trade_offs
                )
                
                recommendation = Recommendation(
                    product=product,
                    match_score=score,
                    hard_matches=hard_matches,
                    soft_matches=soft_matches,
                    trade_offs=trade_offs,
                    unmet_needs=unmet,
                    rationale=insights['rationale'],
                    reviews=insights['reviews']
                )
                
                scored_products.append(recommendation)
        
        scored_products.sort(key=lambda x: x.match_score, reverse=True)
        return scored_products[:3]  # Return top 3 only
    
    def _pre_filter_products(self, products: List[Product], user_query: UserQuery) -> List[Product]:
        filtered = []
        query_lower = user_query.query_text.lower()
        
        is_laptop_query = any(word in query_lower for word in ['laptop', 'notebook', 'computer'])
        is_phone_query = any(word in query_lower for word in ['phone', 'smartphone', 'mobile'])
        
        for product in products:
            if is_laptop_query and product.category != 'Laptop':
                continue
            if is_phone_query and product.category != 'Smartphone':
                continue
            
            max_price = user_query.extracted_constraints.get('max_price')
            if max_price and product.price > max_price * 1.5:
                continue
                
            filtered.append(product)
        
        return filtered if filtered else products[:8]
    
    def _generate_complete_insight(self, product: Product, user_query: UserQuery, 
                                 hard_matches: List[str], soft_matches: List[str], 
                                 trade_offs: List[str]) -> Dict[str, str]:
        """Generate both rationale and reviews in ONE LLM call"""
        
        if not hard_matches and not soft_matches:
            return {
                'rationale': "Compatible with your search criteria.",
                'reviews': "💬 Users appreciate its performance"
            }
        
        try:
            prompt = f"""
            Create product recommendation insight with TWO sections:
            
            USER NEEDS: "{user_query.query_text}"
            PRODUCT: {product.name} by {product.brand} (₹{product.price:,})
            FEATURES: {product.features}
            
            SECTION 1 - TECHNICAL RATIONALE (max 50 words):
            Explain why this matches user needs.
            Matches: {hard_matches + soft_matches}
            
            SECTION 2 - CUSTOMER REVIEWS:
            2-3 short review snippets with emojis.
            
            Format EXACTLY like this:
            RATIONALE: [explanation here]
            REVIEWS: [reviews here]
            """
            
            response = self.llm.generate_content(prompt)
            
            if "RATIONALE:" in response and "REVIEWS:" in response:
                parts = response.split("REVIEWS:")
                rationale = parts[0].replace("RATIONALE:", "").strip()
                reviews = parts[1].strip()
                return {'rationale': rationale, 'reviews': reviews}
            else:
                return self._get_fallback_insights(product, hard_matches, soft_matches)
                
        except Exception as e:
            return self._get_fallback_insights(product, hard_matches, soft_matches)
    
    def _get_fallback_insights(self, product: Product, hard_matches: List[str], 
                              soft_matches: List[str]) -> Dict[str, str]:
        rationale_parts = []
        if hard_matches: rationale_parts.append(f"Meets: {', '.join(hard_matches)}")
        if soft_matches: rationale_parts.append(f"Offers: {', '.join(soft_matches)}")
        
        rationale = " ".join(rationale_parts) if rationale_parts else f"Good {product.category} choice"
        
        if product.category == 'Laptop':
            reviews = "💻 Good performance\n🔋 Reliable battery\n⭐ Well-rated"
        else:
            reviews = "📱 Great features\n🔋 Good battery life\n⭐ User favorite"
        
        return {'rationale': rationale, 'reviews': reviews}
    
    def _score_product(self, product: Product, user_query: UserQuery):
        score = 0.0
        hard_matches = []
        soft_matches = []
        trade_offs = []
        unmet_needs = []
        
        query_lower = user_query.query_text.lower()
        
        # Budget matching
        max_price = user_query.extracted_constraints.get('max_price')
        if max_price:
            if product.price <= max_price:
                score += 0.4
                hard_matches.append(f"Within budget (₹{product.price:,})")
            elif product.price <= max_price * 1.2:
                score += 0.2
                trade_offs.append(f"Slightly over budget")
            else:
                trade_offs.append(f"Over budget")
        
        # Category matching
        if self._basic_category_match(product, user_query):
            score += 0.3
            hard_matches.append("Right category")
        else:
            score -= 0.3
        
        # Feature matching
        if "lightweight" in query_lower and any(word in product.features.lower() for word in ['light', 'lightweight']):
            score += 0.2
            soft_matches.append("Lightweight")
        
        if any(word in query_lower for word in ['coding', 'programming']) and product.category == 'Laptop':
            if any(word in product.specifications.lower() for word in ['ram', 'processor', 'performance']):
                score += 0.2
                soft_matches.append("Good for coding")
        
        # Rating bonus
        if product.rating >= 4.0:
            score += 0.1
        
        score = max(0.0, min(1.0, score))
        return score, hard_matches, soft_matches, trade_offs, unmet_needs
    
    def _basic_category_match(self, product: Product, user_query: UserQuery) -> bool:
        query_lower = user_query.query_text.lower()
        
        if any(word in query_lower for word in ['laptop', 'notebook']) and product.category == 'Laptop':
            return True
        if any(word in query_lower for word in ['phone', 'smartphone']) and product.category == 'Smartphone':
            return True
        if not any(word in query_lower for word in ['laptop', 'phone']):
            return True
        
        return False
    
    def _df_to_products(self) -> List[Product]:
        products = []
        for _, row in self.products_df.iterrows():
            product = Product(
                product_id=row['product_id'],
                name=row['name'],
                category=row['category'],
                brand=row['brand'],
                price=row['price'],
                description=row['description'],
                specifications=row['specifications'],
                features=row['features'],
                rating=row['rating'],
                stock_count=row['stock_count']
            )
            products.append(product)
        return products