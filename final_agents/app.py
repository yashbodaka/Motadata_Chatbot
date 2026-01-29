from flask import Flask, render_template, request, jsonify
import main as pipeline
from utils import render_markdown_to_html

app = Flask(__name__)

@app.route('/')
def index():
    """Render the main HTML page."""
    return render_template('index.html')

@app.route('/ask', methods=['POST'])
def ask():
    """Handle the user's query and return the agent's answer."""
    if not request.json or 'query' not in request.json:
        return jsonify({'error': 'Query not provided'}), 400

    user_query = request.json['query']
    
    # The pipeline functions print logs to the console, which is fine for now.
    # We just need to capture the final answer.

    answer = pipeline.run_pipeline_for_flask(user_query)

    if "❌" in answer:
        return jsonify({'error': answer})

    # Markdown processing is now handled centrally in utils.render_markdown_to_html
    # This includes list formatting and HTML conversion
    html_answer = render_markdown_to_html(answer)
    return jsonify({'answer': html_answer})

if __name__ == '__main__':
    app.run(debug=True, port=5001)
