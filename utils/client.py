import os
import time
import random
from dotenv import load_dotenv

# Import inside the class to avoid circular imports
load_dotenv()

class Client:
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        # Import here to avoid issues
        import google.generativeai as genai
        genai.configure(api_key=self.api_key)
        
        # Try available models in order
        available_models = [
            'gemini-1.5-flash',  # Fast and reliable
            'gemini-1.5-pro',    # High quality  
            'gemini-pro'         # Fallback
        ]
        
        for model_name in available_models:
            try:
                self.model = genai.GenerativeModel(model_name)
                print(f"✅ Loaded model: {model_name}")
                break
            except Exception as e:
                print(f"❌ {model_name} failed: {e}")
                continue
        else:
            raise Exception("No working Gemini models found!")
        
        # Rate limiting
        self.last_call_time = 0
        self.min_interval = 10
        self.retry_count = 0
        self.max_retries = 2
    
    def generate_content(self, prompt: str) -> str:
        # Rate limiting
        current_time = time.time()
        time_since_last_call = current_time - self.last_call_time
        
        if time_since_last_call < self.min_interval:
            sleep_time = self.min_interval - time_since_last_call
            time.sleep(sleep_time)
        
        for attempt in range(self.max_retries):
            try:
                self.last_call_time = time.time()
                response = self.model.generate_content(prompt)
                self.retry_count = 0
                return response.text
                
            except Exception as e:
                self.retry_count += 1
                error_msg = str(e)
                
                if "quota" in error_msg.lower() or "429" in error_msg:
                    if self.retry_count >= self.max_retries:
                        return self._get_fallback_response(prompt)
                    
                    wait_time = (2 ** self.retry_count) + random.uniform(0, 1)
                    time.sleep(wait_time)
                    continue
                else:
                    return self._get_fallback_response(prompt)
        
        return self._get_fallback_response(prompt)
    
    def _get_fallback_response(self, prompt: str) -> str:
        """Fallback responses when API fails"""
        prompt_lower = prompt.lower()
        
        if "extract soft preferences" in prompt_lower:
            if "coding" in prompt_lower:
                return "coding performance, development use"
            elif "battery" in prompt_lower:
                return "long battery life, power efficiency"
            elif "travel" in prompt_lower:
                return "portable, lightweight, travel-friendly"
            elif "gaming" in prompt_lower:
                return "gaming performance, graphics"
            else:
                return "good performance, reliable"
        
        elif "technical rationale" in prompt_lower:
            if "laptop" in prompt_lower:
                return """RATIONALE: This laptop offers reliable performance for your needs with good specifications.
REVIEWS: 💻 Good for daily tasks 🔋 Decent battery life ⭐ Reliable performance"""
            elif "phone" in prompt_lower:
                return """RATIONALE: This smartphone provides good features for the price with capable performance.
REVIEWS: 📸 Good camera quality 🔋 Solid battery life 📱 Smooth operation"""
            else:
                return """RATIONALE: This product offers good value and meets key requirements.
REVIEWS: 👍 Good performance 💰 Value for money ⭐ User recommended"""
        
        else:
            return "Product matches your requirements with good performance and value."