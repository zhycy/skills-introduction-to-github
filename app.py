import os
from flask import Flask, request, render_template, redirect, url_for
from werkzeug.utils import secure_filename
import docx
import openai # For DeepSeek API interaction

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'docx'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload size

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Clean up any old files in the upload folder on startup
print(f"Cleaning up {UPLOAD_FOLDER} directory...")
for filename_on_disk in os.listdir(UPLOAD_FOLDER):
    file_path_on_disk = os.path.join(UPLOAD_FOLDER, filename_on_disk)
    try:
        if os.path.isfile(file_path_on_disk) or os.path.islink(file_path_on_disk):
            os.unlink(file_path_on_disk)
            print(f"Deleted old file: {file_path_on_disk}")
        # Optionally, remove subdirectories if they are not expected
        # elif os.path.isdir(file_path_on_disk):
        #     import shutil
        #     shutil.rmtree(file_path_on_disk)
        #     print(f"Deleted old directory: {file_path_on_disk}")
    except Exception as e_cleanup:
        print(f'Failed to delete {file_path_on_disk}. Reason: {e_cleanup}')
print(f"Cleanup of {UPLOAD_FOLDER} directory finished.")

# DeepSeek API Key - User should set this as an environment variable
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not DEEPSEEK_API_KEY:
    print("Warning: DEEPSEEK_API_KEY environment variable not set. The application will not be able to contact DeepSeek.")

# --- Helper Functions ---
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_docx(filepath):
    try:
        doc = docx.Document(filepath)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error extracting text from docx: {e}")
        return None

def analyze_text_with_deepseek(text_content, user_prompt):
    """
    Sends the text content and user prompt to DeepSeek API for analysis
    using the OpenAI-compatible API.
    """
    if not DEEPSEEK_API_KEY:
        return "Error: DeepSeek API key (DEEPSEEK_API_KEY) is not configured in the environment."

    try:
        # Configuration based on DeepSeek's official documentation:
        # - base_url: "https://api.deepseek.com/v1"
        # - model: "deepseek-chat" (default) or "deepseek-reasoner"
        client = openai.OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url="https://api.deepseek.com/v1"
        )

        completion = client.chat.completions.create(
            model="deepseek-chat",  # Or "deepseek-reasoner" if preferred
            messages=[
                {
                    "role": "system",
                    "content": "You are an AI assistant. Your task is to analyze the provided text from a Word document based on the user's specific instructions. Provide clear, concise, and relevant answers."
                },
                {
                    "role": "user",
                    "content": f"Document Content:\n---\n{text_content}\n---\nUser Instructions:\n---\n{user_prompt}\n---"
                }
            ],
            stream=False # As per DeepSeek documentation example for non-streaming
        )
        return completion.choices[0].message.content
    except openai.APIConnectionError as e:
        print(f"DeepSeek API Connection Error: {e}")
        return f"Error: Could not connect to DeepSeek API. Please check your network and the API endpoint: {e}"
    except openai.RateLimitError as e:
        print(f"DeepSeek API Rate Limit Error: {e}")
        return f"Error: DeepSeek API rate limit exceeded. Please try again later: {e}"
    except openai.AuthenticationError as e:
        print(f"DeepSeek API Authentication Error: {e}")
        return f"Error: DeepSeek API authentication failed. Please check your API key: {e}"
    except openai.APIError as e:
        print(f"DeepSeek API Error: {e}")
        return f"Error: An error occurred with the DeepSeek API: {e}"
    except Exception as e:
        print(f"An unexpected error occurred while interacting with DeepSeek API: {e}")
        return f"Error during analysis: An unexpected error occurred ({type(e).__name__})."

# --- Routes ---
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            # No file part, or bad request
            return render_template('index.html', error="No file selected.", user_prompt=request.form.get('prompt'))

        file = request.files['file']
        user_prompt = request.form.get('prompt', "Summarize the document accurately and concisely.")

        if file.filename == '':
            return render_template('index.html', error="No file selected.", user_prompt=user_prompt)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            try:
                file.save(filepath)
                text_content = extract_text_from_docx(filepath)
            except Exception as e:
                print(f"Error saving or processing file: {e}")
                return render_template('index.html', error=f"Error processing file: {e}", user_prompt=user_prompt)
            finally:
                if os.path.exists(filepath):
                    os.remove(filepath) # Clean up the uploaded file

            if text_content is None:
                return render_template('index.html', error="Could not extract text from the Word file. It might be corrupted or not a valid .docx file.", user_prompt=user_prompt)

            if not DEEPSEEK_API_KEY:
                 return render_template('index.html', error="Application is not configured to connect to the AI service (API key missing). Please contact the administrator.", user_prompt=user_prompt, extracted_text=text_content[:500])


            analysis_result = analyze_text_with_deepseek(text_content, user_prompt)
            return render_template('index.html', result=analysis_result, user_prompt=user_prompt, filename=filename)
        else:
            return render_template('index.html', error="Invalid file type. Please upload a .docx file.", user_prompt=user_prompt)

    return render_template('index.html', result=None, user_prompt="Summarize the document accurately and concisely.")

if __name__ == '__main__':
    # For local development, 0.0.0.0 makes it accessible on the network
    # The default port is 5000 for Flask, but can be overridden by PORT env var.
    # DeepSeek example port was 5001, let's use that for consistency if no PORT is set.
    port = int(os.environ.get('PORT', 5001))
    app.run(debug=True, host='0.0.0.0', port=port)
