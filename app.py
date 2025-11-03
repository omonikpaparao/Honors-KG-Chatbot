import streamlit as st
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal
import re
import pandas as pd
import google.generativeai as genai

# -------------------------------
# Gemini API Configuration
# -------------------------------
genai.configure(api_key="AIzaSyAJGaaUIZI2G6lnFONibdCiaqMA5ALslmw")  # <-- Replace with your Gemini key safely

# -------------------------------
# Load RDF/OWL Knowledge Graph
# -------------------------------
g = Graph()
g.parse("faculty.ttl", format="turtle")

# Namespaces
RVR = Namespace("http://example.org/rvrcollege/faculty#")
FOAF = Namespace("http://xmlns.com/foaf/0.1/")

# -------------------------------
# Streamlit UI Setup
# -------------------------------
st.set_page_config(page_title="Faculty KG Chatbot", layout="centered")
st.header("🎓 RVR & JC College CSE Faculty KG Chatbot")
st.caption("Ask questions about professors, qualifications, research, and more!")

with st.sidebar:
    st.header("💬 Example Questions")
    st.info("""
    Try asking about the 'Name', 'Designation', 'Qualifications', 'Date of Joining in the College', 'Total Experience (As on 18-10-2025)', 'Area of Specialization', 'Research Interests', 'Total Publications', 'Patents Details', 'Author h-index (Scopus)', 'Author h-index (Google Scholar)', 'Cell Number', 'Email' etc.. of our Faculty:
    
    Our CSE Faculty are:
    
    Dr. Sreelatha Malempati
    
    Dr. Chaparala Aparna
    
    Dr. R. Lakshmi Tulasi
    
    Dr. Boyapati Varaprasad Rao
    
    Dr. Meda Srikanth
    
    Sri. Chekka Ratna Babu

    Dr. S.J.R.K Padminivalli V

    Dr. G. Srinivasa Rao

    Dr. Zarapala Sunitha Bai

    Dr. Paladugu Rama Krishna

    Dr. Bhagya Lakshmi Nandipati

    Sri. Eluri Ramesh

    Smt. Mandadi Vasavi

    Mr. Mabubasha

    Sri. Pulicherla Siva Prasad

    Sri. Madamanchi Brahmaiah

    Smt. Zareena Noorbasha

    Ms. Paruchuri Anuradha

    Sri. Sajja Karthik

    Ms. Shaik Jannathul Fridosh

    Mr. Veravalli Chakravarthi

    Smt. Gaddam Mounika

    Mrs. Medikonduru Maithili Saisree

    Mr. Nimmagadda Chandra Sekhar

    Smt. Alekhya Kancharla

    Smt. Jyothi Kameswari U

    Smt. Dhanekula Tejaswini

    Mr. V. K. Pavankumar Padavala

    Mr. Maddala Koteswara Rao

    Mr. Nagulmeera Sayyed

    Mrs. Madhavi Latha Talluri

    Sri. Krosuri Siva Prasada Rao
    - Who are the professors?
    - What are the research interests of Dr. Sreelatha Malempati?
    - What is the qualification of Dr. R. Lakshmi Tulasi?
    - Which professors specialize in Machine Learning?
    - Who has the highest h-index in the faculty?
    """)

# -------------------------------
# Chat History
# -------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display old messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# -------------------------------
# Helper Functions
# -------------------------------
def query_kg(query_str):
    """Execute SPARQL query and return single column results."""
    qres = g.query(query_str)
    return [str(row[0]) for row in qres]

def query_kg_with_multiple_columns(query_str):
    """Execute SPARQL query and return multiple columns as dicts."""
    qres = g.query(query_str)
    results = []
    for row in qres:
        row_dict = {}
        for i, var in enumerate(qres.vars):
            row_dict[var] = str(row[i]) if row[i] else ""
        results.append(row_dict)
    return results

def generate_sparql_from_nl(user_query):
    """Generate SPARQL query using Gemini LLM."""
    try:
        schema_info = """
        Knowledge Graph Schema:
        - Classes: FacultyMember (foaf:Person), GuidanceRecord
        - Properties: hasName, hasDesignation, hasQualifications, totalExperience,
          areaOfSpecialization, hasResearchInterests, totalPublications,
          hIndexScopus, hIndexGoogleScholar, hasEmail, hasCellNumber
        - Namespace: rvr: <http://example.org/rvrcollege/faculty#>
        """

        prompt = f"""
        Convert this natural language question into a valid SPARQL query 
        for the RVR College Faculty Knowledge Graph.

        {schema_info}

        Question: {user_query}

        Important guidelines for SPARQL generation:
        1. For questions about specializations or research areas, check both rvr:areaOfSpecialization and rvr:hasResearchInterests properties
        2. Use CONTAINS or regex functions for partial matching instead of exact matching
        3. Use FILTER(CONTAINS(LCASE(?property), LCASE("search_term"))) for case-insensitive matching
        4. Always include ?faculty a rvr:FacultyMember or ?faculty a foaf:Person in your queries

        Return ONLY the SPARQL query without any explanation or markdown.
        """

        model = genai.GenerativeModel("gemini-2.0-flash", generation_config={
            "temperature": 0.1,
            "top_p": 1,
            "top_k": 1,
            "max_output_tokens": 500
        })

        response = model.generate_content(prompt)
        sparql_query = response.text.strip()
        sparql_query = sparql_query.replace("foaf:Person", "rvr:FacultyMember")


        # Clean markdown if any
        if "```" in sparql_query:
            sparql_query = sparql_query.split("```")[-2].strip()
            
        # Remove 'sparql' prefix if it exists
        if sparql_query.lower().startswith('sparql'):
            sparql_query = sparql_query[len('sparql'):].strip()

        return sparql_query
    except Exception as e:
        st.error(f"Error generating SPARQL: {str(e)}")
        return None

def execute_and_format_sparql(sparql_query):
    """Execute SPARQL and format results."""
    try:
        results = g.query(sparql_query)
        if not results:
            return "No results found."

        rows = []
        for row in results:
            row_dict = {}
            for i, var in enumerate(results.vars):
                row_dict[str(var)] = str(row[i]) if row[i] else "N/A"
            rows.append(row_dict)

        formatted = ""
        if len(rows) == 1:
            formatted = "**Results:**\n\n"
            for k, v in rows[0].items():
                formatted += f"**{k}:** {v}\n"
        else:
            formatted = f"**Found {len(rows)} results:**\n\n"
            for i, r in enumerate(rows):
                formatted += f"**Result {i+1}:**\n"
                for k, v in r.items():
                    formatted += f"- **{k}:** {v}\n"
                formatted += "\n"
        return formatted
    except Exception as e:
        return f"Error executing query: {str(e)}"

# -------------------------------
# Chat Input Logic
# -------------------------------
user_input = st.chat_input("Ask about faculty, research, or contact info...")

if user_input:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Assistant placeholder
    with st.chat_message("assistant"):
        thinking_placeholder = st.empty()
        thinking_placeholder.markdown("🤔 Thinking...")

        try:
            # Generate SPARQL using Gemini
            sparql_query = generate_sparql_from_nl(user_input)
            if sparql_query:
                with st.expander("🔍 View Generated SPARQL Query"):
                    st.code(sparql_query, language="sparql")

                response = execute_and_format_sparql(sparql_query)
            else:
                # ---------------------------
                # Fallback: Rule-based logic
                # ---------------------------
                text = user_input.lower()
                response = None

                # 1️⃣ Department query
                dept_match = re.search(r"(?:in\s+the\s+)?([a-z ]+)\s+department", text)
                if dept_match:
                    dept = dept_match.group(1).upper()
                    q = f"""
                    SELECT ?name ?designation WHERE {{
                        ?x a foaf:Person .
                        ?x rvr:hasName ?name .
                        ?x rvr:hasDesignation ?designation .
                        ?x rvr:areaOfSpecialization ?area .
                        FILTER(CONTAINS(UCASE(?area), "{dept}"))
                    }}
                    """
                    res = query_kg_with_multiple_columns(q)
                    if res:
                        response = f"Faculty in {dept} Department:\n\n"
                        for f in res:
                            response += f"- {f['name']} ({f['designation']})\n"
                    else:
                        response = f"No faculty found in {dept} department."

                # 2️⃣ Research area / specialization
                elif "research" in text or "specialize" in text:
                    name_match = re.search(r"(dr\.?|professor|sri\.?)\s+([a-z .]+)", text)
                    if name_match:
                        prof = name_match.group(2).title()
                        q = f"""
                        SELECT ?interests WHERE {{
                            ?x a foaf:Person .
                            ?x rvr:hasName ?name .
                            ?x rvr:hasResearchInterests ?interests .
                            FILTER(CONTAINS(LCASE(?name), LCASE("{prof}")))
                        }}
                        """
                        res = query_kg(q)
                        response = f"Research interests of {prof}: {res[0]}" if res else f"No research info for {prof}."
                    else:
                        area_match = re.search(r"(?:in|on)\s+([a-z ]+)", text)
                        if area_match:
                            area = area_match.group(1).strip()
                            q = f"""
                            SELECT ?name ?designation WHERE {{
                                ?x a foaf:Person .
                                ?x rvr:hasName ?name .
                                ?x rvr:hasDesignation ?designation .
                                ?x rvr:hasResearchInterests ?ri .
                                FILTER(CONTAINS(LCASE(?ri), LCASE("{area}")))
                            }}
                            """
                            res = query_kg_with_multiple_columns(q)
                            if res:
                                response = f"Faculty specializing in {area}:\n\n"
                                for f in res:
                                    response += f"- {f['name']} ({f['designation']})\n"
                            else:
                                response = f"No faculty found specializing in {area}."

                # 3️⃣ Qualification query
                elif "qualification" in text or "degree" in text:
                    name_match = re.search(r"(dr\.?|professor|mr\.?|mrs\.?)\s+([a-z .]+)", text)
                    if name_match:
                        prof = name_match.group(2).title()
                        q = f"""
                        SELECT ?qual WHERE {{
                            ?x a foaf:Person .
                            ?x rvr:hasName ?name .
                            ?x rvr:hasQualifications ?qual .
                            FILTER(CONTAINS(LCASE(?name), LCASE("{prof}")))
                        }}
                        """
                        res = query_kg(q)
                        response = f"Qualifications of {prof}: {res[0]}" if res else f"No qualifications found for {prof}."

                # 4️⃣ Contact info
                elif "email" in text or "contact" in text or "phone" in text:
                    name_match = re.search(r"(dr\.?|professor|mr\.?|mrs\.?)\s+([a-z .]+)", text)
                    if name_match:
                        prof = name_match.group(2).title()
                        q = f"""
                        SELECT ?name ?email ?phone WHERE {{
                            ?x a foaf:Person .
                            ?x rvr:hasName ?name .
                            ?x rvr:hasEmail ?email .
                            ?x rvr:hasCellNumber ?phone .
                            FILTER(CONTAINS(LCASE(?name), LCASE("{prof}")))
                        }}
                        """
                        res = query_kg_with_multiple_columns(q)
                        if res:
                            f = res[0]
                            response = f"Contact info for {f['name']}:\n\n- Email: {f['email']}\n- Phone: {f['phone']}"
                        else:
                            response = f"No contact info found for {prof}."

                if not response:
                    response = "Sorry, I couldn't find relevant information."

            # Save and show response
            st.session_state.messages.append({"role": "assistant", "content": response})
            thinking_placeholder.markdown(response)

        except Exception as e:
            error_msg = f"⚠️ Error: {str(e)}"
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
            thinking_placeholder.markdown(error_msg)
