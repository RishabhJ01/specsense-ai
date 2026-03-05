import streamlit as st
import pandas as pd
from pipeline.intent_parser import IntentParser
from pipeline.matching_engine import MatchingEngine
# REMOVED: from components.result_enricher import ResultEnricher
import os

# Page configuration
st.set_page_config(
    page_title="SpecSense AI",
    page_icon="🤖", 
    layout="wide"
)

# Initialize session state
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = []
if 'user_query' not in st.session_state:
    st.session_state.user_query = None

@st.cache_data
def load_data():
    try:
        products_df = pd.read_csv('data/product_catalog.csv')
        users_df = pd.read_csv('data/user_profiles.csv')
        return products_df, users_df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame(), pd.DataFrame()

def format_user_profile_display(user_row):
    """Format user profile for readable display"""
    age = user_row['age']
    gender = user_row['gender']
    location = user_row['location']
    budget = user_row['budget_range']
    interests = user_row['interests']
    tech_level = user_row['tech_savviness']
    
    return f"{age} {gender} from {location} | {interests} | Budget: {budget} | Tech: {tech_level}"

def main():
    st.title("🤖 SpecSense AI - Intelligent Product Recommender")
    st.markdown("""
    Describe what you're looking for in natural language and get intelligent, 
    explainable product recommendations!
    
    **Example queries to try:**
    - "Looking for a good smartphone under ₹40,000 with great camera"
    - "I need a lightweight laptop for coding under ₹80,000" 
    - "Gaming laptop with good graphics and display"
    - "Cheapest laptop for basic use"
    """)
    
    # Load data
    products_df, users_df = load_data()
    
    if products_df.empty:
        st.error("No product data loaded. Please check your CSV files.")
        return
    
    # User input
    col1, col2 = st.columns([2, 1])
    
    with col1:
        user_query = st.text_area(
            "Describe what you're looking for:",
            placeholder="e.g., 'Looking for a lightweight laptop under ₹30k, good for coding and battery backup'",
            height=100
        )
    
    with col2:
        st.subheader("👤 Optional User Context")
        
        if not users_df.empty:
            # Create readable user profile options
            user_options = [("No specific user", "")]
            
            for _, user_row in users_df.iterrows():
                display_text = format_user_profile_display(user_row)
                user_options.append((display_text, user_row['user_id']))
            
            # Create selection with readable display but store UUID
            selected_display = st.selectbox(
                "Select user profile:",
                options=[opt[0] for opt in user_options],
                format_func=lambda x: x
            )
            
            # Get the corresponding UUID
            user_id = None
            for display, uuid in user_options:
                if display == selected_display and uuid:
                    user_id = uuid
                    break
            
            # Show selected user details if a user is selected
            if user_id:
                selected_user = users_df[users_df['user_id'] == user_id].iloc[0]
                st.write("**Selected User Details:**")
                st.write(f"**Preferences:** {selected_user['preferences']}")
                st.write(f"**Purchase History:** {selected_user['purchase_history']}")
        else:
            user_id = None
            st.info("No user profiles available")
    
    if st.button("Get Recommendations", type="primary"):
        if not user_query.strip():
            st.error("Please enter your product requirements")
            return
        
        with st.spinner("Analyzing your requirements and finding best matches..."):
            try:
                # Parse intent
                intent_parser = IntentParser()
                
                user_profile = None
                if user_id and not users_df.empty:
                    user_data = users_df[users_df['user_id'] == user_id].iloc[0]
                    from schemas.models import UserProfile
                    user_profile = UserProfile(**user_data.to_dict())
                
                parsed_query = intent_parser.parse_query(user_query, user_profile)
                st.session_state.user_query = parsed_query
                
                # Find matches
                matching_engine = MatchingEngine(products_df)
                recommendations = matching_engine.find_matches(parsed_query)
                st.session_state.recommendations = recommendations
                
            except Exception as e:
                st.error(f"Error processing your request: {e}")
    
    # Display results
    if st.session_state.recommendations:
        st.subheader("🎯 Recommended Products")
        
        # REMOVED: ResultEnricher initialization
        
        for i, rec in enumerate(st.session_state.recommendations):
            with st.expander(f"#{i+1} {rec.product.name} - Match: {rec.match_score:.0%} - ₹{rec.product.price:,.0f}", expanded=i==0):
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    st.write(f"**Brand:** {rec.product.brand}")
                    st.write(f"**Category:** {rec.product.category}")
                    st.write(f"**Rating:** ⭐ {rec.product.rating}/5")
                    st.write(f"**In Stock:** {rec.product.stock_count} units")
                    st.write(f"**Specifications:** {rec.product.specifications}")
                    
                    st.subheader("🤔 Why this product?")
                    st.info(rec.rationale)
                    
                    if rec.hard_matches:
                        st.write("**✅ Matched Criteria:**")
                        for match in rec.hard_matches:
                            st.write(f"- {match}")
                    
                    if rec.soft_matches:
                        st.write("**👍 Soft Matches:**")
                        for match in rec.soft_matches:
                            st.write(f"- {match}")
                
                with col2:
                    if rec.trade_offs:
                        st.write("**⚠️ Trade-offs:**")
                        for tradeoff in rec.trade_offs:
                            st.warning(tradeoff)
                    
                    # Features highlights
                    st.write("**🔧 Key Features:**")
                    features = rec.product.features.split(',')
                    for feature in features[:5]:
                        st.write(f"- {feature.strip()}")
                
                with col3:
                    st.write("**💬 Customer Insights**")
                    
                    # Use the reviews from matching_engine (NO LLM call here)
                    st.success(rec.reviews)
                    
                    # Simple offers logic (no LLM needed)
                    offers = "✅ Available | 🚚 Free Shipping"
                    if rec.product.price > 100000:
                        offers = "💳 No Cost EMI Available"
                    elif rec.product.stock_count < 10:
                        offers = "🔥 Low Stock | ⚡ Fast Delivery"
                    elif rec.product.rating >= 4.5:
                        offers = "⭐ Top Rated | ✅ Best Seller"
                    
                    st.write(f"**🎁 Special Offers:** {offers}")

if __name__ == "__main__":
    main()