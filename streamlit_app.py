import os
import streamlit as st
from app.email_generator import EmailGenerator

st.set_page_config(page_title="AI Email Generator", layout="centered")

st.title("AI Email Generator")
st.caption("Generate professional, personalized emails with LLMs. Placeholders for API keys and models included.")

with st.form(key="email_form"):
    recipient_name = st.text_input("Recipient name (optional)")
    recipient_role = st.text_input("Recipient role / context (optional)")
    subject = st.text_input("Subject")
    purpose = st.text_area("Purpose / Context", help="Explain what you want to accomplish with this email")
    tone = st.selectbox("Tone", ["Professional", "Friendly", "Concise", "Persuasive", "Formal"])  
    length = st.selectbox("Length", ["Short", "Medium", "Long"]) 
    provider = st.selectbox("Provider", ["openai", "cohere", "hf"], index=0)
    model = st.text_input("Model (provider-specific)", value="gpt-4")
    temperature = st.slider("Creativity (temperature)", 0.0, 1.0, 0.2)
    generate_btn = st.form_submit_button("Generate Email")

generator = EmailGenerator()

if generate_btn:
    try:
        prompt_inputs = {
            "recipient_name": recipient_name,
            "recipient_role": recipient_role,
            "subject": subject,
            "purpose": purpose,
            "tone": tone,
            "length": length,
        }
        with st.spinner("Generating email…"):
            result = generator.generate(
                prompt_inputs,
                provider=provider,
                model=model,
                temperature=float(temperature),
            )

        st.subheader("Generated Email")
        st.code(result)
        st.success("Email generated — edit as needed and copy to send.")
    except Exception as e:
        st.error(f"Generation failed: {e}")
