import os
from supabase import create_client, Client
import streamlit as st

@st.cache_resource
def init_supabase() -> Client:
    """Initialize Supabase client"""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    
    if not url or not key:
        st.warning("⚠️ Supabase credentials not found. Please set SUPABASE_URL and SUPABASE_KEY in .env file")
        return None
    
    try:
        supabase: Client = create_client(url, key)
        return supabase
    except Exception as e:
        st.error(f"Error connecting to Supabase: {str(e)}")
        return None

def get_supabase() -> Client:
    """Get Supabase client from session state"""
    if 'supabase' not in st.session_state:
        st.session_state.supabase = init_supabase()
    return st.session_state.supabase
