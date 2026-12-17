
import streamlit as st
import json
import os
from groq import Groq

# Page configuration
st.set_page_config(
    page_title="AI Payment Invoice Extractor",
    page_icon="📄"
)

# Application title
st.title("📄 AI Payment Invoice Extractor")

st.write("Paste your payment invoice email below.")

# Groq API Key input
api_key = st.text_input(
    "Enter your Groq API Key",
    type="password"
)

# Invoice email input
invoice_text = st.text_area(
    "Paste Invoice Email",
    height=250,
    placeholder="Paste your invoice email here..."
)

# Extract invoice button
if st.button("Extract Invoice Details"):

    if not api_key:
        st.error("Please enter your Groq API Key.")

    elif not invoice_text.strip():
        st.warning("Please paste an invoice email.")

    else:
        
        try:
            client = Groq(api_key=api_key)

            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {
                        "role": "system",
                        "content": """
                        Extract the following details from the
                        payment invoice email:

                        1. Invoice Number
                        2. Client Name
                        3. Payment Amount
                        4. Payment Status

                        Return only valid JSON in this format:
                        {
                            "name": "Invoice Number",
                            "client_name": "Client Name",
                            "payment": {
                                "amount": "Payment Amount",
                                "status": "Payment Status"
                            }
                        }

                        If information is missing, write
                        Not mentioned. Never invent information.
                        """
                    },
                    {
                        "role": "user",
                        "content": invoice_text
                    }
                ],
                temperature=0
            )

            result = response.choices[0].message.content
            data = json.loads(result)

            st.success("Invoice extracted successfully!")

            st.subheader("Extracted Invoice Details")

            st.write("Invoice Number:", data.get("name"))
            st.write("Client Name:", data.get("client_name"))

            payment = data.get("payment", {})

            st.write("Payment Amount:", payment.get("amount", "Not mentioned"))
            st.write("Payment Status:", payment.get("status", "Not mentioned"))


        except json.JSONDecodeError:
            st.error("AI returned invalid JSON.")

        except Exception as e:
            st.error(f"Error: {e}")

