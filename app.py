import gradio as gr
from agent import graph
from langchain_core.messages import HumanMessage, AIMessage
import os
import json

# --- 1. Memory Helper ---
def format_history_for_agent(history, new_message):
    lc_messages = []
    if history:
        for turn in history:
            if isinstance(turn, dict): 
                role = turn.get("role")
                content = turn.get("content")
                if role == "user":
                    lc_messages.append(HumanMessage(content=str(content)))
                elif role == "assistant":
                    lc_messages.append(AIMessage(content=str(content)))
    
    lc_messages.append(HumanMessage(content=new_message))
    return lc_messages

# --- 2. Chat Handler ---
async def chat_handler(message, history):
    try:
        input_messages = format_history_for_agent(history, message)
        inputs = {"messages": input_messages}
        
        # Check plot timestamp BEFORE execution
        plot_path = "static/latest_plot.png"
        timestamp_before = 0
        if os.path.exists(plot_path):
            timestamp_before = os.path.getmtime(plot_path)

        # Run Agent
        config = {"recursion_limit": 25}
        result = await graph.ainvoke(inputs, config=config)
        
        bot_message = result["messages"][-1]
        raw_content = bot_message.content
        
        # --- PARSING LOGIC ---
        response_text = ""
        
        # Case A: It's a real List (DeepSeek standard format)
        if isinstance(raw_content, list):
            for block in raw_content:
                if isinstance(block, dict) and "text" in block:
                    response_text += block["text"]
                elif hasattr(block, "text"):
                    response_text += block.text
                else:
                    response_text += str(block)
                    
        # Case B: It's a String (Standard LLM format)
        elif isinstance(raw_content, str):
            response_text = raw_content
            
        # Case C: It's a String that LOOKS like a list (Edge case)
        # e.g. "[{'text': 'Hello'}]"
        if response_text.strip().startswith("[{") and "text" in response_text:
            try:
                # Try to parse it as JSON
                parsed = json.loads(response_text.replace("'", '"')) # Simple fix for single quotes
                if isinstance(parsed, list) and "text" in parsed[0]:
                    response_text = parsed[0]["text"]
            except:
                pass # If parsing fails, just show raw text

        # --- CHECK FOR NEW PLOT ---
        new_plot = None
        if os.path.exists(plot_path):
            timestamp_after = os.path.getmtime(plot_path)
            if timestamp_after > timestamp_before:
                new_plot = plot_path
                # Optional: If you want the chat to be EMPTY when a plot appears, uncomment this:
                # response_text = "Here is the visualization:" 

        return response_text, new_plot

    except Exception as e:
        print(f" Error: {e}")
        return f"System Error: {str(e)}", None

# --- 3. Gradio UI ---
with gr.Blocks(title="NYC 311 Analytics Agent") as demo: 
    gr.Markdown("# 🚖 NYC 311 Analytics Agent")
    
    with gr.Row():
        with gr.Column(scale=2):
            chatbot = gr.Chatbot(height=600)
            msg = gr.Textbox(label="Ask a question", placeholder="e.g., 'Plot top 5 complaint types'")
            clear = gr.ClearButton([msg, chatbot])
            
        with gr.Column(scale=1):
            gr.Markdown("### 📊 Visualization")
            plot_view = gr.Image(label="Latest Plot", type="filepath", interactive=False)

    async def user_turn(user_message, history):
        if history is None: history = []
        return "", history + [{"role": "user", "content": user_message}]

    async def bot_turn(history):
        user_message = history[-1]["content"]
        past_history = history[:-1]
        
        response_text, plot_file = await chat_handler(user_message, past_history)
        
        history.append({"role": "assistant", "content": response_text})
        
        if plot_file:
            return history, plot_file
        else:
            return history, gr.update()

    msg.submit(user_turn, [msg, chatbot], [msg, chatbot], queue=False).then(
        bot_turn, chatbot, [chatbot, plot_view]
    )

# --- 4. Launch ---
if __name__ == "__main__":
    if not os.path.exists("static"):
        os.makedirs("static")
    
    print("Launching Final App...")
    demo.launch(allowed_paths=["static/"], share=False, inbrowser=True)