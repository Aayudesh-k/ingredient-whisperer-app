import streamlit as st
import pandas as pd
from sentence_transformers import SentenceTransformer, util
import google.generativeai as genai
import random  # For random tips (fallback)
import os  # For env var fallback
import requests  # For API fetch

# Load embedding model (~80MB, fast)
@st.cache_resource
def load_model():
    return SentenceTransformer('all-MiniLM-L6-v2')

# Fetch recipes dynamically from TheMealDB API (free, no key needed)
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_recipes(user_query):
    # Search by first ingredient (e.g., "chicken")
    first_ing = user_query.split(',')[0].strip().lower()
    url = f"https://www.themealdb.com/api/json/v1/1/filter.php?i={first_ing}"
    response = requests.get(url)
    if response.status_code == 200:
        try:
            data = response.json()
            meals = data.get('meals') or []  # Safe default if None
            recipes = []
            for meal in meals[:10]:  # Limit to 10
                # Fetch full details
                lookup_url = f"https://www.themealdb.com/api/json/v1/1/lookup.php?i={meal['idMeal']}"
                lookup_resp = requests.get(lookup_url)
                if lookup_resp.status_code == 200:
                    try:
                        lookup_data = lookup_resp.json()
                        full_meals = lookup_data.get('meals') or []
                        if full_meals:
                            full_meal = full_meals[0]
                            # Parse ingredients (strIngredient1 + strMeasure1, etc.)
                            ingredients = []
                            for i in range(1, 21):
                                ing = full_meal[f'strIngredient{i}']
                                meas = full_meal[f'strMeasure{i}']
                                if ing and ing.strip():
                                    ingredients.append(f"{meas.strip()} {ing.strip()}" if meas else ing.strip())
                            recipes.append({
                                'name': full_meal['strMeal'],
                                'ingredients': ', '.join(ingredients[:10]),  # Top 10 for embedding/summary
                                'instructions': full_meal['strInstructions'],  # Full instructions (no truncation)
                                'nutrition': get_calories(user_query)  # Dynamic calories for all user ingredients
                            })
                    except (KeyError, TypeError):
                        continue  # Skip if JSON invalid
            return pd.DataFrame(recipes)
        except (ValueError, TypeError):
            return pd.DataFrame()  # Empty if JSON parse fails
    return pd.DataFrame()  # Empty if error

# Dynamic calories from Open Food Facts API (free, no key) + fallback dict (for all ingredients)
def get_calories(user_query):
    fallback_nutrition = {
        'paneer': '300 cal per 100g',
        'potato': '77 cal per 100g',
        'eggs': '143 cal per 100g',
        'rice': '130 cal per 100g',
        'onions': '40 cal per 100g',
        'curry powder': '250 cal per 100g',  # Common fallback
        'default': '400 cal per 100g'
    }
    
    total_cal = 0
    ingredient_list = [ing.strip().lower() for ing in user_query.split(',')]
    estimates = []
    for ing in ingredient_list:
        # Try API first
        url = f"https://world.openfoodfacts.org/cgi/search.pl?search_terms={ing.replace(' ', '%20')}&search_simple=1&json=1&page_size=1"
        response = requests.get(url)
        if response.status_code == 200:
            try:
                data = response.json()
                products = data.get('products', [])
                if products:
                    product = products[0]
                    calories = product.get('nutriments', {}).get('energy-kcal_per_100g', None)
                    serving = product.get('serving_size', '100g')
                    if calories:
                        estimates.append(f"{calories} cal per {serving} ({ing})")
                        total_cal += calories
                        continue
            except (ValueError, TypeError):
                pass  # Fallback
        
        # Fallback to dict
        key = ing
        if key in fallback_nutrition:
            cal = int(fallback_nutrition[key].split(' ')[0])
            estimates.append(f"{cal} cal per 100g ({ing})")
            total_cal += cal
        else:
            cal = 400
            estimates.append(f"{cal} cal per 100g ({ing})")
            total_cal += cal
    
    avg_cal = total_cal / len(ingredient_list)
    return f"Avg {avg_cal:.0f} cal per 100g (breakdown: {', '.join(estimates[:2])}{'...' if len(estimates) > 2 else ''})"

# Gemini client with fallback (hardcoded key for local/deploy testing)
@st.cache_resource
def get_model():
    api_key = "AIzaSyDO-QZbKSO1M3L6mqVBBaREulTVNKgPX0g"  # Hardcoded for testing—remove for production!
    if not api_key:
        st.error("No Gemini API key found.")
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel('gemini-2.5-flash')  # Stable model (October 2025)

st.title("🍳 Ingredient Whisperer")
st.write("Enter your pantry items (comma-separated) for AI-powered recipe suggestions with a creativity twist!")

# User input
ingredients_input = st.text_input("Your ingredients:", placeholder="e.g., chicken, rice, soy sauce", help="Separate with commas")

if st.button("Whisper Recipes!") and ingredients_input:
    # Validation: At least 2 ingredients
    ingredients_list = [ing.strip() for ing in ingredients_input.split(',')]
    if len(ingredients_list) < 2:
        st.warning("Please enter at least 2 ingredients separated by commas for better matches!")
    else:
        model = load_model()
        recipes = load_recipes(ingredients_input)
        
        if recipes.empty:
            st.warning("No recipes found for your ingredients. Try common ones like 'chicken, rice'.")
        else:
            # Embed user input
            user_query = ingredients_input.lower().strip()
            user_embedding = model.encode(user_query)
            
            # Compute similarity scores for each recipe
            recipes['similarity'] = recipes['ingredients'].apply(
                lambda x: util.cos_sim(user_embedding, model.encode(x.lower()))[0][0].item()
            )
            
            # Sort by similarity (top 3)
            top_recipes = recipes.nlargest(3, 'similarity')
            
            # Creativity score (inverse: low similarity = high creativity for fun combos)
            top_recipes['creativity'] = 1 - top_recipes['similarity']  # 0-1 scale
            
            for idx, row in top_recipes.iterrows():
                # Generate custom recipe with Gemini (specific prompt to avoid hallucinations) - FIRST & BOLDED HEADLINE
                prompt = f"Generate a concise, step-by-step recipe using ONLY {user_query} as the main ingredients. Inspire from {row['name']} but adapt to available items. Under 150 words, add one unique twist. No hallucinations—stick to simple cooking."
                with st.spinner("Whispering custom recipe..."):
                    gem_model = get_model()
                    if gem_model:
                        try:
                            response = gem_model.generate_content(prompt)
                            custom_recipe = response.text
                            # Use custom recipe as bolded headline
                            st.markdown(f"**{custom_recipe.split('.')[0][:50]}...** (Inspired by {row['name']})")  # First sentence as headline
                            st.write(custom_recipe)
                        except Exception as e:
                            st.warning(f"Gemini error: {str(e)[:100]}... Skipping custom recipe.")
                            st.subheader(f"**Inspired by {row['name']}** (Similarity: {row['similarity']:.2f} | Creativity: {row['creativity']:.2f})")
                    else:
                        st.warning("Skipping custom recipe—API key issue.")
                        st.subheader(f"**Inspired by {row['name']}** (Similarity: {row['similarity']:.2f} | Creativity: {row['creativity']:.2f})")
                
                # Base recipe details (after custom)
                st.write(f"**Ingredients match:** {row['ingredients']}")
                st.write(f"**Quick Steps:** {row['instructions']}")
                st.write(f"**Nutrition Estimate:** {row['nutrition']}")
                
                # Dynamic tip generated by Gemini (based on recipe and user ingredients)
                tip_prompt = f"Generate one short, practical kitchen tip for {row['name']} using {user_query}. Keep it under 50 words, fun and useful."
                with st.spinner("Generating tip..."):
                    if gem_model:
                        try:
                            tip_response = gem_model.generate_content(tip_prompt)
                            kitchen_tip = tip_response.text
                            st.info(kitchen_tip)
                        except Exception as e:
                            # Fallback random tip
                            tips = ["Kitchen Tip: Use leftovers for tomorrow's breakfast!", "Kitchen Tip: Swap soy for tamari for gluten-free!", "Kitchen Tip: Pair with a fresh salad?", "Kitchen Tip: Double the onions for extra sweetness!", "Kitchen Tip: Add garlic for a flavor boost!"]
                            st.info(random.choice(tips))
                    else:
                        tips = ["Kitchen Tip: Use leftovers for tomorrow's breakfast!", "Kitchen Tip: Swap soy for tamari for gluten-free!", "Kitchen Tip: Pair with a fresh salad?", "Kitchen Tip: Double the onions for extra sweetness!", "Kitchen Tip: Add garlic for a flavor boost!"]
                        st.info(random.choice(tips))

# Sidebar
with st.sidebar:
    st.header("About")
    st.write("**What it does:** Turns your fridge scraps into creative recipes with AI matching & generation.")
    st.write("**Tech:** Streamlit, Sentence Transformers for similarity, Google Gemini for recipes, TheMealDB API for dynamic data, Open Food Facts for nutrition.")
    st.write("**GitHub:** [https://github.com/Aayudesh-k/ingredient-whisperer-app.git]")  # Update after deploy