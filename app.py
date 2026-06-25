import streamlit as st
import pandas as pd
import json
import time
import io
from rank import rank_candidates, compute_final_score, generate_all_reasonings

st.set_page_config(page_title="RedRob Candidate Ranker", layout="wide")

st.title("Intelligent Candidate Discovery & Ranking")
st.markdown("Upload a small sample of candidates (JSONL) to test the ranking pipeline.")

uploaded_file = st.file_uploader("Upload candidates.jsonl (sample)", type=["jsonl", "json"])

if uploaded_file is not None:
    # Read file
    content = uploaded_file.read().decode("utf-8")
    
    candidates = []
    
    if uploaded_file.name.endswith(".json"):
        # Probably a JSON array
        try:
            candidates = json.loads(content)
        except json.JSONDecodeError:
            st.error("Invalid JSON file.")
    else:
        # JSONL
        for line in content.splitlines():
            line = line.strip()
            if line:
                candidates.append(json.loads(line))
                
    st.info(f"Loaded {len(candidates)} candidates.")
    
    if st.button("Run Ranking Pipeline"):
        with st.spinner("Scoring candidates..."):
            start_time = time.time()
            
            # Score
            scored = []
            for candidate in candidates:
                # Basic hard filter (skipped in sandbox to show all)
                # Or we can include it to be true to the pipeline
                result = compute_final_score(candidate)
                scored.append(result)
                
            # Rank
            top_100 = rank_candidates(scored)
            
            # Reason
            top_100 = generate_all_reasonings(top_100)
            
            elapsed = time.time() - start_time
            st.success(f"Pipeline completed in {elapsed:.2f}s")
            
            # Display results
            results = []
            for entry in top_100:
                results.append({
                    "Rank": entry["rank"],
                    "ID": entry["candidate_id"],
                    "Score": f"{entry['final_score']:.4f}",
                    "Title": entry["profile"].get("current_title", ""),
                    "Company": entry["profile"].get("current_company", ""),
                    "YoE": entry["profile"].get("years_of_experience", 0),
                    "Reasoning": entry["reasoning"],
                    "Honeypot": "⚠️" if entry["honeypot_score"] > 0.5 else ""
                })
                
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
            
            # CSV Download
            csv = df[["ID", "Rank", "Score", "Reasoning"]].rename(columns={"ID": "candidate_id", "Rank": "rank", "Score": "score", "Reasoning": "reasoning"}).to_csv(index=False)
            st.download_button(
                label="Download submission.csv",
                data=csv,
                file_name="submission.csv",
                mime="text/csv",
            )
