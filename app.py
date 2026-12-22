
import streamlit as st
from src.llm import extract_location, extract_preferences, chat_with_ai
from src.places import search_places
from src.recommender import rerank_places
from src.memory import init_memory, load_messages, save_message, clear_messages
from src.profile import init_profile, get_profile, update_profile, clear_profile

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ExploreUSA",
    page_icon="🗺️",
    layout="wide"
)

# --------------------------------------------------
# INITIALIZE MEMORY AND PROFILE
# --------------------------------------------------

init_memory()
init_profile()

# --------------------------------------------------
# APP TITLE
# --------------------------------------------------

st.title("🗺️ ExploreUSA 🇺🇸")

st.caption(
    "Discover places across the United States "
    "through conversational, AI-assisted search."
)

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.subheader("Your saved preferences")

    profile = get_profile()
    preferences = profile.get("preferences", [])

    if preferences:
        for pref in preferences:
            st.write(f"• {pref}")
    else:
        st.caption(
            "Preferences you share can be saved here "
            "for future recommendations."
        )

    if st.button("Clear saved preferences"):
        clear_profile()
        st.success("Preferences cleared.")
        st.rerun()

    if st.button("Clear conversation history"):
        clear_messages()
        st.success("Conversation history cleared.")
        st.rerun()

    st.markdown("---")

    st.caption(
        "ExploreUSA uses a public places dataset. "
        "Venue attributes such as atmosphere or current "
        "opening hours may not be available."
    )

# --------------------------------------------------
# DISPLAY PREVIOUS CONVERSATION
# --------------------------------------------------

messages = load_messages()

for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------

prompt = st.chat_input(
    "What kind of places are you looking for?"
)

if prompt:

    save_message("user", prompt)

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner(
            "Understanding your request and searching places..."
        ):

            try:
                # Extract city and state from user request
                location = extract_location(prompt)

                city = location.get("city")
                state = location.get("state")

                # Extract user preferences
                new_preferences = extract_preferences(prompt)

                # Load existing preferences
                current_profile = get_profile()

                saved = current_profile.get("preferences", [])

                # Combine old and new preferences without duplicates
                combined = list(
                    dict.fromkeys(saved + new_preferences)
                )

                # Save updated preferences
                update_profile("preferences", combined[:20])

                # Ask user for location if missing
                if not city or not state:

                    answer = (
                        "I can help find places! Please include "
                        "a city and state in your request, "
                        "for example: **Find cozy cafes in "
                        "Champaign, Illinois.**"
                    )

                    st.markdown(answer)

                    save_message("assistant", answer)

                else:

                    # Retrieve candidate places from dataset
                    candidates = search_places(
                        city,
                        state,
                        query=prompt,
                        limit=50
                    )

                    # Handle no matching results
                    if candidates.empty:

                        answer = (
                            f"I couldn't find matching places "
                            f"for **{city}, {state}** in the dataset. "
                            "Try another city or a broader request."
                        )

                        st.markdown(answer)

                        save_message("assistant", answer)

                    else:

                        # Rank places using recommendation system
                        ranked = rerank_places(
                            candidates,
                            user_query=prompt,
                            profile=get_profile(),
                            top_k=8
                        )

                        # Generate AI response
                        answer = chat_with_ai(
                            user_query=prompt,
                            city=city,
                            state=state,
                            places=ranked,
                            profile=get_profile()
                        )

                        st.markdown(answer)

                        # Display retrieved places
                        with st.expander(
                            "Places retrieved from the dataset"
                        ):

                            display_cols = [
                                c for c in [
                                    "name",
                                    "category",
                                    "city",
                                    "state",
                                    "address",
                                    "confidence",
                                    "semantic_score"
                                ]
                                if c in ranked.columns
                            ]

                            st.dataframe(
                                ranked[display_cols],
                                use_container_width=True,
                                hide_index=True
                            )

                        # Save AI response to conversation history
                        save_message("assistant", answer)

            except Exception as exc:

                answer = (
                    "Something went wrong while processing "
                    "your request. Check that your Groq API key, "
                    "dependencies, and dataset are configured. "
                    f"\n\nTechnical detail: "
                    f"`{type(exc).__name__}: {exc}`"
                )

                st.error(answer)

                save_message("assistant", answer)
