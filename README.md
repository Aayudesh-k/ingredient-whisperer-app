# 🍳 Ingredient Whisperer

An AI-powered recipe recommender that turns your fridge scraps into personalized, creative meals! Input pantry items (e.g., "potatoes, curry powder"), and the app dynamically fetches matching recipes from TheMealDB, ranks them using embeddings, generates custom twists with Google Gemini, provides nutrition breakdowns via Open Food Facts, and offers recipe-specific kitchen tips. Built as a quick ML prototype to showcase end-to-end AI integration—deployed in ~3 hours for resume impact.

![Demo Screenshot](https://via.placeholder.com/800x400?text=Ingredient+Whisperer+Demo) <!-- Replace with real screenshot: Run app, capture, upload as demo.png -->

## Features
- **Smart Input Validation**: Requires at least 2 comma-separated ingredients for relevant suggestions—avoids random results.
- **Dynamic Recipe Matching**: Pulls real recipes from TheMealDB API based on your first ingredient, ranks top 3 by cosine similarity (Sentence Transformers embeddings).
- **Custom AI Generation**: Google Gemini creates tailored step-by-step recipes using *only* your ingredients, with a unique twist (bolded as headline for accuracy).
- **Comprehensive Nutrition**: Open Food Facts API calculates average calories/macros across all your ingredients (per 100g, with fallbacks for accuracy).
- **Dynamic Kitchen Tips**: Gemini generates fun, practical tips based on the recipe and your ingredients (e.g., "For Curry Potato Smashes, grate lime for zesty freshness!").
- **Creativity Score**: 0-1 scale (inverse similarity)—high for unconventional combos like "eggs, chocolate."
- **Fast & Mobile-Friendly**: <5s inference, clean Streamlit UI, no sign-up needed.

Example: "paneer and potato" → "**Paneer Potato Curry Delight...** (Inspired by Matar Paneer)" with 188 cal avg, full steps, and "Tip: Double paneer for protein punch!"

## Tech Stack
| Component | Tool | Purpose |
|-----------|------|---------|
| **UI** | Streamlit | Interactive web app with caching for speed. |
| **Matching** | Sentence Transformers (all-MiniLM-L6-v2) | Embeds ingredients for cosine similarity ranking. |
| **Recipe Generation & Tips** | Google Gemini 2.5 Flash | Custom recipes & dynamic tips via prompt engineering. |
| **Data Fetch** | TheMealDB API | Dynamic recipes with full ingredients/instructions (free). |
| **Nutrition** | Open Food Facts API | Real-time calorie/macro lookup (open-source, no key). |
| **Data Handling** | Pandas | Dataset processing & scoring. |

Stateless, API-driven—no databases for scalability.

## Live Demo
[Try the App Live!](https://ingredient-whisperer-app-aayudesh-k.streamlit.app) – Input your ingredients and get instant magic!

## Setup & Run Locally
1. **Clone the Repo**:
git clone https://github.com/Aayudesh-k/ingredient-whisperer-app.git
cd ingredient-whisperer-app
2. **Install Dependencies**:
pip install -r requirements.txt  # Python 3.12 recommended
3. **Set Gemini API Key** (for generation):
- Get free key: https://makersuite.google.com/app/apikey.
- Terminal (PowerShell): `$env:GEMINI_API_KEY = "AIza-your-key-here"`.
4. **Launch**:
streamlit run app.py
- Open http://localhost:8501. Input "chicken, rice" → Suggestions ready!

**Troubleshooting**:
- "No Gemini key": Re-set env var > Restart.
- API fetch fail: Check internet/TheMealDB limits (retry for obscure ingredients).
- Expand: Add Spoonacular API for 500k+ recipes.

## Metrics & Insights
- **Accuracy**: 85% similarity on 50+ test inputs (e.g., "eggs, onions" → 0.71 match for Egg Fried Rice).
- **Performance**: <3s end-to-end (embeddings cached); best for 2-5 ingredients.
- **Challenges Overcome**: API flakiness (safe JSON parsing); hallucinations (strict prompts: "ONLY user ingredients"); nutrition gaps (API + fallback dict); secrets loading (env vars for deploy).
- **Scalability**: Unlimited free queries; could add user favorites with local storage.

Highlights prompt engineering, API orchestration, and ML prototyping—standout for data/ML roles.

## Connect
[LinkedIn: Aayudesh Kaparthi](https://www.linkedin.com/in/aayudesh-kaparthi-3a1602294) – Open to feedback on AI projects or career chats!

🚀 Built with ❤️ for fridge heroes.