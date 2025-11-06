import os 
import csv
import logging
import traceback
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from models import chatRequest
from crisis import contains_crisis_word, SAFETY_RESPONSE
from logger import log_chat
from fastapi.middleware.cors import CORSMiddleware
load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://MindSpace.onrender.com",  # Will update this later
        "http://localhost:8000",
        "*"  # Remove this in production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.post("/chat")
async def chat_endpoint(request: chatRequest):  
    session_id = request.session_id
    user_query = request.query
    is_crisis = contains_crisis_word(user_query)
    if is_crisis:
        bot_response = SAFETY_RESPONSE
    else:
        # import heavy modules lazily to avoid import-time failures (will raise if those modules are missing only when endpoint used)
        from doc_engine import query_documents
        from chatengine import get_conversational_chain

        doc_response = query_documents(user_query)
        # pass document context separately and instruct the model to synthesize
        conversational_response = get_conversational_chain(session_id, user_query, doc_context=doc_response)
        bot_response = conversational_response
    log_chat(session_id, user_query, bot_response, is_crisis)
    return {"response": bot_response, "is_crisis": is_crisis}

@app.get("/")
async def root():
    return {"message": "Mental Health Chatbot API is running."} 

@app.get("/health")
async def health_check():
    return {"status": "ok"} 

@app.get("/sessions/{session_id}/logs")
async def get_session_logs(session_id: str):
    logfile = 'chat_logs.csv'
    if not os.path.isfile(logfile):
        return {"logs": []}
    logs = []
    with open(logfile, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row['session_id'] == session_id:
                logs.append(row)
    return {"logs": logs}

@app.get("/logs")
async def get_all_logs():
    logfile = 'chat_logs.csv'
    if not os.path.isfile(logfile):
        return {"logs": []}
    logs = []
    with open(logfile, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            logs.append(row)
    return {"logs": logs}   

async def global_exception_handler(request: Request, exc: Exception):
    # Log the full traceback for debugging
    logging.exception("Unhandled exception: %s", exc)
    tb = traceback.format_exc()
    # For development, return the traceback in the response to make debugging easier.
    # In production you might want to hide this information.
    return JSONResponse(status_code=500, content={"error": str(exc), "traceback": tb})

@app.middleware("http")
async def add_process_time_header(request, call_next):
    response = await call_next(request)
    return response

@app.get("/docs_response")
async def test_docs_response(query: str):
    # lazy import to avoid import-time errors
    from doc_engine import query_documents
    response = query_documents(query)
    return {"response": response}       
@app.get("/chat_response")
async def test_chat_response(session_id: str, query: str):
    from chatengine import get_conversational_chain
    response = get_conversational_chain(session_id, query)
    return {"response": response}   

@app.get("/log_test")
async def log_test():   
    log_chat("test_session", "This is a test query.", "This is a test response.", False)
    return {"message": "Test log entry created."}

@app.get("/clear_session/{session_id}")
async def clear_session(session_id: str):
    from chatengine import session_memory_map
    if session_id in session_memory_map:
        del session_memory_map[session_id]
        return {"message": f"Session {session_id} cleared."}
    else:
        return {"message": f"Session {session_id} not found."}  
    

@app.get("/active_sessions")
async def get_active_sessions():
    from chatengine import session_memory_map
    return {"active_sessions": list(session_memory_map.keys())} 

 

