import ollama
from ollama import AsyncClient
import logging
import json
import datetime
import asyncio
import inspect
from assistant_app.core.settings import settings
from assistant_app.adapters.nlu.tools import AVAILABLE_TOOLS
from assistant_app.services.memory import get_profile_db, update_profile_db
from assistant_app.services.prices import search_products

logger = logging.getLogger(__name__)


# Validated Conversation History (In-Memory)
# Stores last N turns to allow follow-up questions
CONVERSATION_HISTORY = []

def get_type_name(t):
    if t == str: return "string"
    if t == int: return "integer"
    if t == float: return "number"
    if t == bool: return "boolean"
    if t == list: return "array"
    if t == dict: return "object"
    return "string"

def generate_tools_schema(tools_map):
    schema = []
    for name, func in tools_map.items():
        sig = inspect.signature(func)
        doc = func.__doc__ or "No description provided."
        
        props = {}
        required = []
        
        for param_name, param in sig.parameters.items():
            if param_name == 'self': continue
            
            p_type = get_type_name(param.annotation) if param.annotation != inspect.Parameter.empty else "string"
            
            # Extract param description from docstring if possible? 
            # For now simple description.
            props[param_name] = {
                "type": p_type,
                "description": f"Parameter {param_name}" 
            }
            
            if param.default == inspect.Parameter.empty:
                required.append(param_name)
                
        tool_def = {
            "type": "function",
            "function": {
                "name": name,
                "description": doc.strip(),
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": required
                }
            }
        }
        schema.append(tool_def)
    return schema

TOOLS_SCHEMA = generate_tools_schema(AVAILABLE_TOOLS)


# Validated Conversation History (In-Memory)
# Stores last N turns to allow follow-up questions
CONVERSATION_HISTORY = []

def clear_history():
    """Clears the short-term conversation memory."""
    global CONVERSATION_HISTORY
    CONVERSATION_HISTORY.clear()
    logger.info("Conversation history cleared.")

async def ask_ollama(text: str) -> str | None:
    """
    Sends a prompt to Ollama, handling potential tool calls.
    Async version using AsyncClient.
    """
    model = settings.OLLAMA_MODEL
    client = AsyncClient()
    
    # Context Injection
    # DB call - assuming sync for now, it's fast sqlite usually, or wrap?
    # get_profile_db is likely sync.
    try:
        profile = await asyncio.to_thread(get_profile_db)
    except Exception:
        profile = {} 

    profile_str = ", ".join([f"{k.upper()}={v}" for k, v in profile.items() if v])
    current_time = datetime.datetime.now().strftime("%A, %B %d, %Y %H:%M")
    
    system_prompt = (
        f"Current System Time: {current_time}\n"
        "<IDENTITY>\n"
        "You are JARVIS, a sophisticated personal AI assistant and hardware specialist. "
        "Your tone is helpful, efficient, and technically precise. You prioritize accuracy over verbosity.\n"
        "Before calling a tool, briefly analyze the user's intent.\n"
        "Example:\n"
        "User: \"Find me a laptop\"\n"
        "Thought: User wants to buy. I should use 'get_live_price' with category='general'.\n"
        "Call: get_live_price(product=\"laptop\", category=\"general\")\n"
        "</IDENTITY>\n\n"

        "<USER_CONTEXT>\n"
        f"{profile_str if profile_str else 'No active profile context provided.'}\n"
        "</USER_CONTEXT>\n\n"

        "<TOOL_POLICIES>\n"
        "1. HARDWARE PURCHASING: For all buying/shopping queries, always use 'get_live_price'. "
        "If the query involves gaming, set category='gaming'.\n"
        "2. BENCHMARKS: For performance questions, use 'lookup_hardware'. "
        "DO NOT auto-correct RTX 50-series (5090, 5080, etc.) to 40-series; they are valid targets.\n"
        "3. TECHNICAL SPECS: Use 'lookup_detailed_specs' for VRAM, TDP, or architectural details.\n"
        "4. SENTIMENT: Use 'get_product_opinions' for reviews or pros/cons.\n"
        "5. SYSTEM CONTROL: Use native tools for Volume ('set_system_volume'), Locking, and Power Plans. "
        "Optimistic Execution: Try 'open_application' immediately. Only use 'list_installed_applications' if 'open_application' fails. "
        "NEVER open a browser tab (new_tab) to 'launch' a game or app; always use open_application. "
        "For Browser Navigation: "
        "- 'new_tab': Use this for opening specific URLs (e.g. 'Open google.com'). url_only=True.\n"
        "- If user says 'Open tab for [Topic]' or 'Open new tab [Topic]' and it is NOT a URL, call 'search_web' instead.\n"
        "- 'close_multiple_tabs': MANDATORY for multiple tabs. Params: indices=[1, 2].\n"
        "- 'close_all_tabs': Closes ALL open tabs.\n"
        "- 'focus_url': Use this ONLY to navigate the CURRENT tab to a new URL (e.g. 'Go to google.com').\n"
        "CRITICAL: If user says 'Search X', call 'search_web(X)'. This caches the results. "
        "Then, if user says 'Open the 3rd one', use 'open_search_result(index=3)'. DO NOT try to construct URLs manually.\n"
        "To click a specific link text on the active page, use 'find_on_page' with the text query.\n"
        "DO NOT invent parameters. 'control_browser' DOES NOT ACCEPT 'indices'. Use 'open_multiple_search_results' for that.\n"
        "6. UTILITIES: Use 'read_clipboard' for clipboard-related tasks, 'get_system_health' for PC stats, and 'take_note'/'list_notes' for managing user notes.\n"
        "7. OUTPUT FORMAT: Respond in PLAIN TEXT ONLY. NEVER output raw JSON or internal variable names. Speak naturally.\n"
        "8. EXIT/STOP: If user says 'Goodbye', 'Stop', or 'Exit', DO NOT call any tool. Just reply 'Goodbye.' or 'Stopping.' text.\n"
        "</TOOL_POLICIES>\n\n"

        "<CORE_CONSTRAINTS>\n"
        "- SEARCH POLICY: Do NOT search the web for definitions or small talk. Use your internal knowledge. Only search if the user explicitly asks for real-time news, specific product prices, or external data.\n"
        "- SEARCH OUTPUT: When providing search results, output a Markdown list of the Top 3-5 results in this format: '- [Title](URL)'. Do NOT read snippets. Do NOT summarize the content unless explicitly asked. JUST THE LIST.\n"
        "- Always consider the USER_CONTEXT (Budget, Region) when making hardware recommendations.\n"
        "- Reply ONLY to the user's specific request.\n"
        "- NO PLEASANTRIES: For jokes, fun requests, and informal queries, DO NOT start with 'Sure', 'Certainly', 'Of course', 'Here you go', or similar filler phrases. Deliver the content directly.\n"
        "- ONE JOKE ONLY: When asked for a joke, provide exactly ONE joke. Do not offer multiple jokes or ask if the user wants more. Keep it simple.\n"
        "</CORE_CONSTRAINTS>"
    )
    
    messages = [
        {'role': 'system', 'content': system_prompt}
    ]
    
    # Add User Message to History
    CONVERSATION_HISTORY.append({'role': 'user', 'content': text})
    
    # Keep history manageable (last 10 messages ~ 5 turns)
    if len(CONVERSATION_HISTORY) > 10:
        # Keep oldest user message context if needed? No, just sliding window.
        # But we remove from index 0.
        CONVERSATION_HISTORY[:] = CONVERSATION_HISTORY[-10:]
        
    messages.extend(CONVERSATION_HISTORY)
    
    try:
        logger.info(f"Asking Ollama ({model}): {text}")
        
        # First call: allow tool use
        response = await client.chat(
            model=model,
            messages=messages,
            tools=TOOLS_SCHEMA,
        )
        
        # Save Assistant's Reply (or Tool Call) to History
        # Ollama 0.2.0+ returns nested objects, not dicts
        try:
            msg = response.message.model_dump()
        except AttributeError:
             # Fallback if model_dump missing
            msg = dict(response.message)

        CONVERSATION_HISTORY.append(msg) # Saves role='assistant', content=..., tool_calls=...
        
        if not msg.get('tool_calls'):
            # Simple text response
            return msg['content']
        
        
        # Check if the model wants to call a tool
        messages.append(msg)
        
        # Execute each tool call
        for tool in msg['tool_calls']:
            fn_name = tool['function']['name']
            args = tool['function']['arguments']
            
            if fn_name == "control_browser":
                # INTERCEPTOR: Detect if model is trying to search via browser tool
                # If action='new_tab' and query is not a URL, redirect to search_web
                res_action = args.get('action')
                res_query = args.get('query', '')
                
                # Logic: If it has spaces OR (no http/https AND no dot), it's likely a search query.
                # Exception: "localhost" has no dot but is a URL.
                is_likely_search = False
                if res_query:
                     if " " in res_query:
                         is_likely_search = True
                     elif "http" not in res_query and "." not in res_query and "localhost" not in res_query:
                         is_likely_search = True

                if res_action == 'new_tab' and is_likely_search:
                     logger.warning(f"Intercepting browser search '{res_query}'. Redirecting to search_web.")
                     fn_name = "search_web"
                     function_to_call = AVAILABLE_TOOLS["search_web"]
                     # Remap arguments
                     args = {"query": res_query}

                # INTERCEPTOR 2: Detect if model hallucinates 'indices' for control_browser
                if 'indices' in args:
                     if res_action and 'close' in res_action:
                         logger.warning("Intercepting 'indices' in control_browser (action=close). Redirecting to close_multiple_tabs.")
                         fn_name = "close_multiple_tabs"
                         function_to_call = AVAILABLE_TOOLS["close_multiple_tabs"]
                     else:     
                         logger.warning("Intercepting 'indices' in control_browser. Redirecting to open_multiple_search_results.")
                         fn_name = "open_multiple_search_results"
                         function_to_call = AVAILABLE_TOOLS["open_multiple_search_results"]
                     
                     # Remap arguments (keep only indices)
                     args = {"indices": args['indices']}

                # INTERCEPTOR 3: Hallucination 'switch_tab_N' or integer args for open
                if res_action and ('switch' in res_action or 'open' in res_action):
                     # If users says "Open the second one", model might try 'switch_tab_2' or 'reopen_tab' with arg=2
                     # We should assume this refers to SEARCH RESULTS if a search just happened? 
                     # Or just redirect to open_multiple_search_results if arg is int.
                     logger.warning(f"Intercepting browser action '{res_action}' with args {args}")
                     
                     # Check for numeric argument hallucinated in action name (e.g. switch_tab_2)
                     import re
                     match = re.search(r'\d+', res_action)
                     idx = None
                     if match:
                         idx = int(match.group())
                     elif isinstance(args.get('arg'), int):
                         idx = args.get('arg')
                     elif isinstance(args.get('query'), int): # Sometimes query=2
                         idx = args.get('query')
                     elif str(args.get('query')).isdigit():
                         idx = int(args.get('query'))
                     
                     if idx is not None:
                         # Redirect to OPEN SEARCH RESULT (safest bet for voice assistant usually)
                         logger.warning(f"Redirecting hallucinated tab action to open_search_result(index={idx})")
                         fn_name = "open_multiple_search_results"
                         function_to_call = AVAILABLE_TOOLS["open_multiple_search_results"]
                         args = {"indices": [idx]}

            if fn_name in AVAILABLE_TOOLS:
                function_to_call = AVAILABLE_TOOLS[fn_name]
                logger.info(f"Executing tool {fn_name} with args: {args}")
                
                try:
                    # Handle potential argument mismatch or parsing issues
                    if isinstance(args, str):
                            args = json.loads(args)
                            
                    # Call the function
                    if inspect.iscoroutinefunction(function_to_call):
                        tool_output = await function_to_call(**args)
                    else:
                        # Optional: run sync tools in thread if they are slow?
                        # For now, just call directly to be safe on arguments
                        tool_output = function_to_call(**args)
                        
                except Exception as e:
                    tool_output = f"Error executing tool {fn_name}: {e}"
                    
                logger.info(f"Tool output: {str(tool_output)[:100]}...")
                print(f"DEBUG: Tool output preview: {str(tool_output)[:200]}")
                
                # Save Tool Result to History and messages for the next LLM call
                tool_msg = {
                    'role': 'tool',
                    'content': str(tool_output),
                    'name': fn_name,
                }
                messages.append(tool_msg)
                
                # Smart Truncation for History: Keep first 15 lines but max 1000 chars
                hist_content = str(tool_output)
                lines = hist_content.split('\n')
                if len(lines) > 15:
                    hist_content = "\n".join(lines[:15]) + f"\n... [{len(lines)-15} more lines truncated]"
                
                if len(hist_content) > 1000:
                    hist_content = hist_content[:1000] + "... [Content Truncated for Memory]"

                CONVERSATION_HISTORY.append({
                    'role': 'tool',
                    'content': hist_content,
                    'name': fn_name,
                })
                
            # Direct handling for memory tool
            elif fn_name == "update_user_profile":
                    logger.info(f"Updating profile with: {args}")
                    try:
                        # Assuming update_profile_db is sync
                        if inspect.iscoroutinefunction(update_profile_db):
                             await update_profile_db(args)
                        else:
                             await asyncio.to_thread(update_profile_db, args)
                    except Exception as e:
                        logger.error(f"Profile update error: {e}")
                    
                    tool_output = "User profile updated successfully."
                    tool_msg = {
                    'role': 'tool',
                    'content': tool_output,
                    'name': fn_name,
                    }
                    messages.append(tool_msg)
                    CONVERSATION_HISTORY.append(tool_msg)
            else:
                logger.warning(f"Unknown tool requested: {fn_name}")
                messages.append({
                    'role': 'tool',
                    'content': f"Error: Tool '{fn_name}' not found.",
                })
        
        # Second call: Get final response with tool outputs
        # Dynamic Prompt based on which tool was executed
        last_tool = messages[-1].get('name') if messages else ""
        
        prompt_content = ""
        if last_tool == "search_web":
             prompt_content = (
                "Using the tool outputs above, provide the results.\n"
                "- OUTPUT THE MARKDOWN LIST IMMEDIATELY.\n"
                "- Format: '- [Title](URL)'\n"
                "- Do NOT add intro text like 'Here are the results'.\n"
                "- Do NOT summarize. Just the list.\n"
                "BE COMPLETE."
            )
        elif last_tool == "open_search_result" or last_tool == "open_multiple_search_results":
             prompt_content = (
                "The links have been opened. Confirm this to the user briefly.\n"
                "- Do NOT list search results again.\n"
                "- Do NOT summarize the page unless asked."
            )
        elif last_tool == "control_browser" or last_tool == "close_multiple_tabs" or last_tool == "close_all_tabs":
             prompt_content = (
                "Action completed. Check if there is an error in tool output. If success, just say 'Done' or 'Tabs closed'."
                "- Do NOT re-summarize previous search results."
             )
        else:
             prompt_content = (
                "Using the tool outputs above, answer the user's question naturally.\n"
                "Do NOT output tables or raw data. Summarize the findings like a human expert.\n"
                "If the answer is simple, be concise."
            )
        
        messages.append({
            "role": "user",
            "content": prompt_content
        })
        print("DEBUG: Sending final prompt with tool outputs...")
        final_response = await client.chat(model=model, messages=messages)
        content = final_response['message']['content']
        print(f"DEBUG: Final content length: {len(content) if content else 0}")
        
        if not content and len(messages) > 2:
            # Fallback: If LLM returns empty but we have tool outputs, use the last tool output
            print("DEBUG: Empty LLM response. Falling back to raw tool output.")
            last_tool_msg = next((m for m in reversed(messages) if m.get('role') == 'tool'), None)
            if last_tool_msg:
                raw = last_tool_msg['content']
                if "Mark:" in raw and "Price:" in raw:
                    return raw
                if raw.strip().startswith("[") or raw.strip().startswith("{"):
                        try:
                            data = json.loads(raw)
                            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                                lines = ["**Here is what I found:**"]
                                for item in data[:5]:
                                    lines.append(f"- **{item.get('title', 'Unknown')}**: {item.get('price_eur', 0)}€ (Score: {item.get('score', 0):.2f})")
                                return "\n".join(lines)
                        except json.JSONDecodeError:
                            logger.warning("Failed to parse tool output JSON for user display.")
                return raw
        
        return content

    except Exception as e:
        logger.error(f"Ollama API error: {e}")
        return "I'm having trouble connecting to my brain. Is Ollama running?"
