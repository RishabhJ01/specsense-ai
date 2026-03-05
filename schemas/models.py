from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class Product(BaseModel):
    product_id: int
    name: str
    category: str
    brand: str
    price: float
    description: str
    specifications: str
    features: str
    rating: float
    stock_count: int

class UserProfile(BaseModel):
    user_id: str
    age: int
    gender: str
    income_level: str
    location: str
    preferences: str
    interests: str
    purchase_history: str
    budget_range: str
    tech_savviness: str

class UserQuery(BaseModel):
    query_text: str
    extracted_constraints: Dict[str, Any] = {}
    soft_preferences: List[str] = []
    user_context: Optional[Dict[str, Any]] = None

class Recommendation(BaseModel):
    product: Product
    match_score: float
    hard_matches: List[str]
    soft_matches: List[str]
    trade_offs: List[str]
    unmet_needs: List[str]
    rationale: str
    reviews: str